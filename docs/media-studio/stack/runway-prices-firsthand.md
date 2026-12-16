# Runway API prices, read first-hand from the provider documentation

- URLs fetched (all on host docs.dev.runwayml.com, via curl with a research User-Agent, 30 s timeout):
  - https://docs.dev.runwayml.com/guides/pricing/ (HTTP 200, 149,544 bytes; main source)
  - https://docs.dev.runwayml.com/usage/tiers/ (HTTP 200; linked from the pricing page; tiers and monthly spend)
  - https://docs.dev.runwayml.com/usage/autobilling/ (HTTP 200; linked from the pricing page; top-ups)
- Fetch date: 2026-12-16
- Read first-hand from the provider's documentation page; not checked against the account's billing page.
- Method: tables were extracted from the HTML with python (tags stripped, rows kept verbatim). Values below are the page's own wording. Only the column marked **computed** is arithmetic, and it is labelled as such.

## 1. Price of a credit

- Stated sentence (verbatim): "Each generation you run on Runway Dev costs credits. Credits can be purchased for $0.01 per credit in the developer portal for a project. Sales tax may apply depending on your location."
- Price of one credit: **US$0.01** (stated).
- Page sentence on routers (verbatim): "Generations routed through a Model Router are billed at the standard rate of whichever model the router selects."

## 2. Video models

Columns: the pricing cell is verbatim. Resolution and audio are taken from the row label only where the page puts them there; otherwise the page does not state them, and that is written out. **US$ per second (computed)** = leading credits-per-second figure x US$0.01, computed only where the cell starts with a single per-second figure; cells with extra input-video, reference or minimum charges are flagged, and the flagged figure excludes those extras. **5 s / 10 s (computed)** = that per-second figure x 5 or x 10, before any stated minimum or rounding.

| Model (as on page) | Pricing (verbatim) | Resolution (from label) | Audio (from label / text) | US$ per second (computed) | 5 s clip, US$ (computed) | 10 s clip, US$ (computed) | Flags |
|---|---|---|---|---|---|---|---|
| kling2.5_turbo_pro | 12 credits per second | not stated | not stated | 0.120 | 60 cr = US$0.60 | 120 cr = US$1.20 |  |
| kling3.0_standard (no audio) | 9 credits per second | not stated | no (label) | 0.090 | 45 cr = US$0.45 | 90 cr = US$0.90 |  |
| kling3.0_standard (audio) | 13 credits per second | not stated | yes (label) | 0.130 | 65 cr = US$0.65 | 130 cr = US$1.30 |  |
| kling3.0_pro (no audio) | 12 credits per second | not stated | no (label) | 0.120 | 60 cr = US$0.60 | 120 cr = US$1.20 |  |
| kling3.0_pro (audio) | 17 credits per second | not stated | yes (label) | 0.170 | 85 cr = US$0.85 | 170 cr = US$1.70 |  |
| kling3.0_4k | 43 credits per second | not stated | not stated | 0.430 | 215 cr = US$2.15 | 430 cr = US$4.30 |  |
| klingO3_standard | 13 credits per second | not stated | not stated | 0.130 | 65 cr = US$0.65 | 130 cr = US$1.30 |  |
| klingO3_pro | 17 credits per second | not stated | not stated | 0.170 | 85 cr = US$0.85 | 170 cr = US$1.70 |  |
| klingO3_4k | 43 credits per second | not stated | not stated | 0.430 | 215 cr = US$2.15 | 430 cr = US$4.30 |  |
| kling_4_flash (720p) | 9.4 credits per second without input video; with input video, 6.3 credits per second of output plus 6.3 credits per second of the greater of total input-video duration and output duration. Rounded up to the next credit; 29-credit minimum | 720p | included (text: "includes audio at the same price") | 0.094 | 47 cr = US$0.47 | 94 cr = US$0.94 | cell has further terms; computed figure is base rate only; stated minimum applies |
| kling_4 (720p) | 20% off through November 30, 2026 UTC: 12.56 credits per second without an input video; with an input video, 7.52 credits per second of output plus 7.52 credits per second of the greater of total input-video duration and output duration. List price: 15.7 and 9.4 credits per second | 720p | included (text: "Kling 4.0 includes audio") | not computed (cell has discounted/other terms; see verbatim) | not computed | not computed |  |
| kling_4 (1080p) | 20% off through November 30, 2026 UTC: 18.8 credits per second without an input video; with an input video, 11.28 credits per second of output plus 11.28 credits per second of the greater of total input-video duration and output duration. List price: 23.5 and 14.1 credits per second | 1080p | included (text: "Kling 4.0 includes audio") | not computed (cell has discounted/other terms; see verbatim) | not computed | not computed |  |
| kling_4_5 (480p) | 6.6 credits per second (draft previews), rounded up to the next credit (20-credit minimum at 3 s) | 480p | not stated | 0.066 | 33 cr = US$0.33 | 66 cr = US$0.66 | cell has further terms; computed figure is base rate only; stated minimum applies; rounding per page |
| kling_4_5 (1080p) | 24.6 credits per second for direct generation and draft enhancement, rounded up to the next credit (74-credit minimum at 3 s) | 1080p | not stated | 0.246 | 123 cr = US$1.23 | 246 cr = US$2.46 | cell has further terms; computed figure is base rate only; stated minimum applies; rounding per page |
| pixverse_v7 (480p) | 3.552 credits per second of output and reference video, rounded up to a whole credit (11-credit minimum at 3 s); image and audio references add no charge | 480p | not stated | 0.036 | 17.76 cr = US$0.18 | 35.52 cr = US$0.36 | cell has further terms; computed figure is base rate only; stated minimum applies; rounding per page |
| pixverse_v7 (720p) | 7.104 credits per second of output and reference video, rounded up to a whole credit (22-credit minimum at 3 s); image and audio references add no charge | 720p | not stated | 0.071 | 35.52 cr = US$0.36 | 71.04 cr = US$0.71 | cell has further terms; computed figure is base rate only; stated minimum applies; rounding per page |
| pixverse_v7 (1080p) | 14.208 credits per second of output and reference video, rounded up to a whole credit (43-credit minimum at 3 s); image and audio references add no charge | 1080p | not stated | 0.142 | 71.04 cr = US$0.71 | 142.08 cr = US$1.42 | cell has further terms; computed figure is base rate only; stated minimum applies; rounding per page |
| pixverse_v7 (2k) | 26.64 credits per second of output and reference video, rounded up to a whole credit (80-credit minimum at 3 s); image and audio references add no charge | 2k | not stated | 0.266 | 133.2 cr = US$1.33 | 266.4 cr = US$2.66 | cell has further terms; computed figure is base rate only; stated minimum applies; rounding per page |
| happywan (480p) | 5 credits per second of output, plus 5 credits per second of input video | 480p | not stated | 0.050 | 25 cr = US$0.25 | 50 cr = US$0.50 | cell has further terms; computed figure is base rate only |
| happywan (720p) | 10 credits per second of output, plus 10 credits per second of input video | 720p | not stated | 0.100 | 50 cr = US$0.50 | 100 cr = US$1.00 | cell has further terms; computed figure is base rate only |
| happywan (1080p) | 20 credits per second of output, plus 20 credits per second of input video | 1080p | not stated | 0.200 | 100 cr = US$1.00 | 200 cr = US$2.00 | cell has further terms; computed figure is base rate only |
| happywan_prime (480p) | 6.8 credits per second of output, plus 4.08 credits per second of input video | 480p | not stated | 0.068 | 34 cr = US$0.34 | 68 cr = US$0.68 | cell has further terms; computed figure is base rate only |
| happywan_prime (720p) | 14 credits per second of output, plus 8.4 credits per second of input video | 720p | not stated | 0.140 | 70 cr = US$0.70 | 140 cr = US$1.40 | cell has further terms; computed figure is base rate only |
| happywan_prime (1080p) | 28 credits per second of output, plus 16.8 credits per second of input video | 1080p | not stated | 0.280 | 140 cr = US$1.40 | 280 cr = US$2.80 | cell has further terms; computed figure is base rate only |
| wan3 (480p) | 5 credits per second | 480p | not stated | 0.050 | 25 cr = US$0.25 | 50 cr = US$0.50 |  |
| wan3 (720p) | 10 credits per second | 720p | not stated | 0.100 | 50 cr = US$0.50 | 100 cr = US$1.00 |  |
| wan3 (1080p) | 20 credits per second | 1080p | not stated | 0.200 | 100 cr = US$1.00 | 200 cr = US$2.00 |  |
| wan3_prime (480p) | 6.8 credits per second | 480p | not stated | 0.068 | 34 cr = US$0.34 | 68 cr = US$0.68 |  |
| wan3_prime (720p) | 14 credits per second | 720p | not stated | 0.140 | 70 cr = US$0.70 | 140 cr = US$1.40 |  |
| wan3_prime (1080p) | 28 credits per second | 1080p | not stated | 0.280 | 140 cr = US$1.40 | 280 cr = US$2.80 |  |
| seedance2_5 (480p) | 20 credits per second of output, plus 10 credits per second of input and reference video (combined video capped at 30 seconds); reference images and audio are free (80 credit minimum per generation) | 480p | not stated | 0.200 | 100 cr = US$1.00 | 200 cr = US$2.00 | cell has further terms; computed figure is base rate only; stated minimum applies |
| seedance2_5 (720p) | 30 credits per second of output, plus 15 credits per second of input and reference video (combined video capped at 30 seconds); reference images and audio are free (80 credit minimum per generation) | 720p | not stated | 0.300 | 150 cr = US$1.50 | 300 cr = US$3.00 | cell has further terms; computed figure is base rate only; stated minimum applies |
| seedance2_5 (1080p) | 68 credits per second of output, plus 34 credits per second of input and reference video (combined video capped at 30 seconds); reference images and audio are free (80 credit minimum per generation) | 1080p | not stated | 0.680 | 340 cr = US$3.40 | 680 cr = US$6.80 | cell has further terms; computed figure is base rate only; stated minimum applies |
| seedance2_5 (4K) | 110 credits per second of output, plus 57 credits per second of input and reference video (combined video capped at 30 seconds); reference images and audio are free (80 credit minimum per generation) | 4K | not stated | 1.100 | 550 cr = US$5.50 | 1100 cr = US$11.00 | cell has further terms; computed figure is base rate only; stated minimum applies |
| seedance2_5_flash (480p) | 13 credits per second of output, plus 7 credits per second of input and reference video (combined video capped at 30 seconds); reference images and audio are free (52 credit minimum per generation) | 480p | not stated | 0.130 | 65 cr = US$0.65 | 130 cr = US$1.30 | cell has further terms; computed figure is base rate only; stated minimum applies |
| seedance2_5_flash (720p) | 20 credits per second of output, plus 10 credits per second of input and reference video (combined video capped at 30 seconds); reference images and audio are free (52 credit minimum per generation) | 720p | not stated | 0.200 | 100 cr = US$1.00 | 200 cr = US$2.00 | cell has further terms; computed figure is base rate only; stated minimum applies |
| grok_imagine_1_5 (480p) | 10 credits per second, plus 1 credit per image or audio reference (including an image-to-video start frame) | 480p | not stated | 0.100 | 50 cr = US$0.50 | 100 cr = US$1.00 | cell has further terms; computed figure is base rate only |
| grok_imagine_1_5 (720p) | 16 credits per second, plus 1 credit per image or audio reference (including an image-to-video start frame) | 720p | not stated | 0.160 | 80 cr = US$0.80 | 160 cr = US$1.60 | cell has further terms; computed figure is base rate only |
| grok_imagine_1_5 (1080p) | 29 credits per second, plus 1 credit per image or audio reference (including an image-to-video start frame) | 1080p | not stated | 0.290 | 145 cr = US$1.45 | 290 cr = US$2.90 | cell has further terms; computed figure is base rate only |
| grok_imagine_1_5_lite (480p) | 2 credits per second, plus 1 credit for an image-to-video start frame | 480p | not stated | 0.020 | 10 cr = US$0.10 | 20 cr = US$0.20 | cell has further terms; computed figure is base rate only |
| grok_imagine_1_5_lite (720p) | 3 credits per second, plus 1 credit for an image-to-video start frame | 720p | not stated | 0.030 | 15 cr = US$0.15 | 30 cr = US$0.30 | cell has further terms; computed figure is base rate only |
| grok_imagine_1_5_lite (1080p) | 14 credits per second, plus 1 credit for an image-to-video start frame | 1080p | not stated | 0.140 | 70 cr = US$0.70 | 140 cr = US$1.40 | cell has further terms; computed figure is base rate only |
| seedance2 (480p) | 14 credits per second (56 credit minimum per generation) | 480p | not stated | 0.140 | 70 cr = US$0.70 | 140 cr = US$1.40 | cell has further terms; computed figure is base rate only; stated minimum applies |
| seedance2 (720p) | 30 credits per second (56 credit minimum per generation) | 720p | not stated | 0.300 | 150 cr = US$1.50 | 300 cr = US$3.00 | cell has further terms; computed figure is base rate only; stated minimum applies |
| seedance2 (1080p) | 40 credits per second (56 credit minimum per generation) | 1080p | not stated | 0.400 | 200 cr = US$2.00 | 400 cr = US$4.00 | cell has further terms; computed figure is base rate only; stated minimum applies |
| seedance2 (4K) | 150 credits per second (56 credit minimum per generation) | 4K | not stated | 1.500 | 750 cr = US$7.50 | 1500 cr = US$15.00 | cell has further terms; computed figure is base rate only; stated minimum applies |
| seedance2_fast (480p) | 11 credits per second (44 credit minimum per generation) | 480p | not stated | 0.110 | 55 cr = US$0.55 | 110 cr = US$1.10 | cell has further terms; computed figure is base rate only; stated minimum applies |
| seedance2_fast (720p) | 24 credits per second (44 credit minimum per generation) | 720p | not stated | 0.240 | 120 cr = US$1.20 | 240 cr = US$2.40 | cell has further terms; computed figure is base rate only; stated minimum applies |
| seedance2_mini (480p) | 7 credits per second (28 credit minimum per generation) | 480p | not stated | 0.070 | 35 cr = US$0.35 | 70 cr = US$0.70 | cell has further terms; computed figure is base rate only; stated minimum applies |
| seedance2_mini (720p) | 15 credits per second (28 credit minimum per generation) | 720p | not stated | 0.150 | 75 cr = US$0.75 | 150 cr = US$1.50 | cell has further terms; computed figure is base rate only; stated minimum applies |
| h3_max (480p) | 5 credits per second | 480p | not stated | 0.050 | 25 cr = US$0.25 | 50 cr = US$0.50 |  |
| h3_max (768p) | 8 credits per second | 768p | not stated | 0.080 | 40 cr = US$0.40 | 80 cr = US$0.80 |  |
| hailuo3 (768P) | 10 credits per second, plus 2 credits per reference image or keyframe (including an image-to-video start frame); reference video billed at the same per-second rate as output (capped at 15 seconds) | 768P | not stated | 0.100 | 50 cr = US$0.50 | 100 cr = US$1.00 | cell has further terms; computed figure is base rate only |
| hailuo3 (2K) | 15 credits per second, plus 2 credits per reference image or keyframe (including an image-to-video start frame); reference video billed at the same per-second rate as output (capped at 15 seconds) | 2K | not stated | 0.150 | 75 cr = US$0.75 | 150 cr = US$1.50 | cell has further terms; computed figure is base rate only |
| aleph2 | 28 credits per second (56 credit minimum per generation) | not stated | not stated | 0.280 | 140 cr = US$1.40 | 280 cr = US$2.80 | cell has further terms; computed figure is base rate only; stated minimum applies |
| gen4.5 | 12 credits per second | not stated | not stated | 0.120 | 60 cr = US$0.60 | 120 cr = US$1.20 |  |
| gen4_turbo | 5 credits per second | not stated | not stated | 0.050 | 25 cr = US$0.25 | 50 cr = US$0.50 |  |
| act_two | 5 credits per second | not stated | not stated | 0.050 | 25 cr = US$0.25 | 50 cr = US$0.50 |  |
| veo3.1 (audio) | 40 credits per second | not stated | yes (label) | 0.400 | 200 cr = US$2.00 | 400 cr = US$4.00 |  |
| veo3.1 (no audio) | 20 credits per second | not stated | no (label) | 0.200 | 100 cr = US$1.00 | 200 cr = US$2.00 |  |
| veo3.1_fast (audio) | 15 credits per second | not stated | yes (label) | 0.150 | 75 cr = US$0.75 | 150 cr = US$1.50 |  |
| veo3.1_fast (no audio) | 10 credits per second | not stated | no (label) | 0.100 | 50 cr = US$0.50 | 100 cr = US$1.00 |  |
| happyhorse_1_0 (720p) | 15 credits per second | 720p | not stated | 0.150 | 75 cr = US$0.75 | 150 cr = US$1.50 |  |
| happyhorse_1_0 (1080p) | 30 credits per second | 1080p | not stated | 0.300 | 150 cr = US$1.50 | 300 cr = US$3.00 |  |
| gemini_omni_flash (text to video) | 10 credits per second | not stated | not stated | 0.100 | 50 cr = US$0.50 | 100 cr = US$1.00 |  |
| gemini_omni_flash (image to video) | 10 credits per second, plus 1 credit for the first-frame image | not stated | not stated | 0.100 | 50 cr = US$0.50 | 100 cr = US$1.00 | cell has further terms; computed figure is base rate only |
| gemini_omni_flash (video to video) | 11 credits per second of input video (capped at 10 seconds), plus 1 credit per reference image | not stated | not stated | 0.110 | 55 cr = US$0.55 | 110 cr = US$1.10 | cell has further terms; computed figure is base rate only |
| gemini_omni_flash_1.2 (360p) | 2 credits per second, plus 1 credit per reference image or keyframe and 1 credit per second of input video | 360p | not stated | 0.020 | 10 cr = US$0.10 | 20 cr = US$0.20 | cell has further terms; computed figure is base rate only |
| gemini_omni_flash_1.2 (720p) | 7 credits per second, plus 1 credit per reference image or keyframe and 1 credit per second of input video | 720p | not stated | 0.070 | 35 cr = US$0.35 | 70 cr = US$0.70 | cell has further terms; computed figure is base rate only |
| gemini_omni_flash_1.2 (1080p) | 10 credits per second, plus 1 credit per reference image or keyframe and 1 credit per second of input video | 1080p | not stated | 0.100 | 50 cr = US$0.50 | 100 cr = US$1.00 | cell has further terms; computed figure is base rate only |
| gemini_omni_flash_1.2 (4K) | 21 credits per second, plus 1 credit per reference image or keyframe and 1 credit per second of input video | 4K | not stated | 0.210 | 105 cr = US$1.05 | 210 cr = US$2.10 | cell has further terms; computed figure is base rate only |
| gemini_omni_flash_1.1 (360p) | 3.4 credits per second, plus 1 credit per reference image (including an image-to-video start frame) and 1 credit per second of input video | 360p | not stated | 0.034 | 17 cr = US$0.17 | 34 cr = US$0.34 | cell has further terms; computed figure is base rate only |
| gemini_omni_flash_1.1 (720p) | 10 credits per second, plus 1 credit per reference image (including an image-to-video start frame) and 1 credit per second of input video | 720p | not stated | 0.100 | 50 cr = US$0.50 | 100 cr = US$1.00 | cell has further terms; computed figure is base rate only |
| gemini_omni_flash_1.1 (1080p) | 15 credits per second, plus 1 credit per reference image (including an image-to-video start frame) and 1 credit per second of input video | 1080p | not stated | 0.150 | 75 cr = US$0.75 | 150 cr = US$1.50 | cell has further terms; computed figure is base rate only |
| gemini_omni_flash_1.1 (4K) | 30 credits per second, plus 1 credit per reference image (including an image-to-video start frame) and 1 credit per second of input video | 4K | not stated | 0.300 | 150 cr = US$1.50 | 300 cr = US$3.00 | cell has further terms; computed figure is base rate only |

- Lowest stated base per-second rate in the table: grok_imagine_1_5_lite (480p) at 2 credits/s = US$0.020/s (computed). Note that several of the cheapest rows carry extra per-reference charges on the page.
- Highest stated base per-second rate: seedance2 (4K) at 150 credits/s = US$1.50/s (computed).

Other video-related charges stated on the page (verbatim):
- "These formats add a per-second surcharge on top of the model's rate. Available on Gen-4.5 and Aleph 2.0": prores, png_sequence = 5 credits per second; 10-bit and HDR profiles = 20 credits per second, or 40 credits per second when the output is larger than 4 megapixels (roughly 4K).
- Seedance 2.5 example (verbatim): "At 4K, a 5-second Seedance 2.5 generation without video references costs 550 credits ($5.50)."
- Kling 4.0 (verbatim): "Through November 30, 2026 UTC, the list-price charge is rounded up, then discounted 20% and rounded up again ... List prices apply from December 1, 2026 UTC."
- Kling 3.0 / O3 audio (verbatim): "Kling 3.0 Standard and Pro use the no-audio rate when audio is false." "Kling O3 is billed at the rates above whether or not audio is false."

## 3. Image, audio and other models (second, shorter table)

Prices are the page's wording, verbatim. No US$ column is computed here because most rows are per-image or per-character with resolution or quality tiers; the US$ equivalent is the credit count x US$0.01.

| Modality | Model | Pricing (verbatim) |
|---|---|---|
| image | gen4_image | 5 credits per 720p image, or 8 credits per 1080p image |
| image | gen4_image_turbo | 2 credits per image, any resolution |
| image | muse_image | 1 credit per image, any resolution |
| image | grok_imagine_image_2 | 4–8 credits per image, by quality and resolution, plus 1 credit per reference image (details) |
| image | minimax_h3_image | 3–18 credits per image, or 4–27 with highspeed: true, by resolution and reference count (details) |
| image | seedream5.5 | 2 credits per 1K or 1.5K image, 4 credits per 2K image, plus 0.8 credits per reference image (details) |
| image | seedream5.5_layers | 2 credits per 1K or 1.5K image, 4 credits per 2K or auto image, for the base image and each layer (details) |
| image | seedream5_pro | 5 credits per 1K image, 9 credits per 2K image |
| image | seedream5_pro_layers | 3 credits per 1K or 1.5K image, 5 credits per 2K or auto image, for the base image and each layer (details) |
| image | seedream5_lite | 4 credits per image, any resolution |
| image | seedream5_flash | 2 credits per image, any resolution |
| image | gemini_image3_pro | 20 credits per 1K or 2K image, 40 credits per 4K image |
| image | gemini_image3.1_flash | 5 credits per 512px image, 7 credits per 1K image, 11 credits per 2K image, 16 credits per 4K image |
| image | gemini_image3.1_flash_lite | 4 credits per 1K image |
| image | nano_banana_3 | 4 credits per 1K image, 6 credits per 2K image, 12 credits per 4K image, 35 credits per 8K image. Mask edits are billed at the 1K price; SVG designs at 24 credits each |
| image | nano_banana_3_layers | 24 credits per decomposition, however many layers it returns |
| image | nano_banana_2.1 | 4 credits per 1K image, 6 credits per 2K image, 12 credits per 4K image |
| image | ideogram_4_5 | 1–25 credits per image, by quality (details) |
| image | ideogram_4_0 | 4–11 credits per image, by quality (details) |
| image | ideogram_vector | 11–35 credits per SVG, by endpoint, quality and references (details) |
| image | gpt_image_2 | 1–41 credits per image, by quality and resolution (details) |
| image | gpt_image_2_6_flare | 2–19 credits per PNG, JPEG, or WebP image, plus 1 credit per reference image; GIF and SVG priced separately (details) |
| image | gpt_image_2_6_sunburst | 2–19 credits per PNG, JPEG, or WebP image, plus 1 credit per reference image; GIF and SVG priced separately (details) |
| image | gpt_image_2_5_flare | 1–75 credits per image, by quality, resolution and aspect ratio, plus 1 credit per reference image (details) |
| image | gpt_image_2_5_sunburst | 1–75 credits per image, by quality, resolution and aspect ratio, plus 1 credit per reference image (details) |
| image | bria_fibo_1_5 | 5 credits per 1MP image, 10 credits per 4MP image |
| image | bria_fibo_edit_1_5 | 5 credits per image |
| image | gemini_2.5_flash | 5 credits per image, any resolution |
| audio / voice | mirelo_sfx_2_1 | 2 credits per second of audio per variant, rounded up to the next credit (minimum 1 credit) |
| audio / voice | seed_audio | 0.25 credits per second (5 credit minimum per generation) |
| audio / voice | eleven_v4 | 2.2 credits per 1,000 characters until October 12, 2026 PT, then 5 credits per 1,000 characters (minimum 1 credit) |
| audio / voice | eleven_v4_turbo | 3 credits per 1,000 characters (minimum 1 credit) |
| audio / voice | eleven_v3 | 1 credit per 50 characters (minimum 1 credit) |
| audio / voice | eleven_multilingual_v2 | 1 credit per 50 characters |
| audio / voice | eleven_text_to_sound_v2 | 1 credit per second of requested audio, rounded up (minimum 1 credit). Without duration, a 30-credit deposit is held and unused seconds are refunded after generation |
| audio / voice | eleven_music_v2_5 | 196 credits per 10 minutes of requested length (about 0.33 credits per second), rounded up to the next credit (minimum 1 credit) |
| audio / voice | mirelo_sfx_2_0 | 2 credits per second of audio per variant, rounded up to the next credit (minimum 1 credit) |
| audio / voice | eleven_voice_isolation | 1 credit per 6s of audio |
| audio / voice | eleven_voice_dubbing | 1 credit per 2s of audio |
| audio / voice | eleven_multilingual_sts_v2 | 1 credit per 3s of audio |
| real-time / avatar | gwm1_avatars (real-time sessions) | 2 credits upfront, then 2 credits per 6 seconds |
| real-time / avatar | gwm1_avatars (avatar videos, POST /v1/avatar_videos) | 1 credit per 3 seconds of video. Text scripts add 1 credit per 50 characters, rounded up, for speech generation (2 credit minimum per video) |

## 4. Recipes, 3D, upscale, frame-rate and HDR (verbatim, other sections of the page)

| Item | Pricing (verbatim) |
|---|---|
| product_ad | 720p: 200 credits for a 4 second video, plus 36 credits per additional second. 1080p: 216 credits for a 4 second video, plus 40 credits per additional second. (4 second minimum, 15 second maximum per generation) |
| product_swap | 720p: 212 credits for a 4 second video, plus 36 credits per additional second. 1080p: 228 credits for a 4 second video, plus 40 credits per additional second. (4 second minimum, 15 second maximum per generation) |
| product_ugc | 720p: 192 credits for a 4 second video, plus 36 credits per additional second. 1080p: 208 credits for a 4 second video, plus 40 credits per additional second. (4 second minimum, 15 second maximum per generation) |
| multi_shot_video | 720p: 13 credits per second of video. 1080p: 17 credits per second of video. (5 second minimum, 15 second maximum per generation) |
| ad_localization | 21 credits per localized image |
| marketing_stock_image | 8 credits per call for prompt processing, plus 1-20 credits per generated image by quality (same 1K/2K tiers as Image Generation Pricing) x outputCount. Default (outputCount: 4, quality: high): 88 credits total. |
| product_campaign_image | 36 credits per 1080p image (4 images generated per call) |
| trellis_2 (3D) | 25 at resolution: 512, 30 at 1024 (default), 35 at 1536 (credits per mesh) |
| tripo3d_h3_1 (3D) | 10 for text input or 20 for image input, plus texture and geometry options (credits per mesh) |
| hunyuan_3d_3_1_pro (3D) | 38, plus 15 for each enabled option (credits per mesh) |
| magnific_precision_upscaler_v2 | 25 credits per image, or 150 credits when output exceeds 4096px |
| nano_banana_3_upscale | 6 credits per 2K image, 12 credits per 4K image, 35 credits per 8K image |
| magnific_video_upscaler_creative | Billed per output frame: Credits = ceil(USD / 0.01), where USD = rate x fps x duration_seconds. Minimum 1 credit. Rates: 720p/1k $0.007, 2k $0.009, 4k $0.012 per frame. |
| enhance_frame_rate | 1 credit per 2 seconds (billed per second of input) |
| ruby (SDR to HDR) | 20 credits per second; 40 credits per second when the source is larger than 4 megapixels (roughly 4K) |

## 5. Tiers, limits, purchases, expiry (from the pricing page and its linked pages)

- Minimum purchase: not stated on the pricing page. Autobilling "recharge amount" must be at least 1000 credits (or $10) (usage/autobilling page, verbatim).
- Credit expiry: not stated on any of the three pages read.
- Tiers (usage/tiers page; "Max spend/mo." and purchase criteria are verbatim): Tier 1 max spend/mo $100, no purchase criterion listed; Tier 2 $500, "Immediately after $50 purchased"; Tier 3 $2,000, "Immediately after $100 purchased"; Tier 4 $20,000, "Immediately after $1,000 purchased"; Tier 5 $100,000, "Immediately after $5,000 purchased".
- Max gens/day by tier (verbatim row values, the page lists them per model group; the text extraction does not map each column to a single model, so only the tier-level figures above are relied on): Tier 1 50 to 200; Tier 2 500 to 1,000; Tier 3 1,000 to 2,000; Tier 4 5,000 to 10,000; Tier 5 25,000 to 30,000.
- Monthly spend cap: "the amount of money your project is allowed to spend on credits in a 30-day window" (usage/tiers); autobilling is capped at the remaining monthly spend, and "If your project's remaining monthly spend is below $10, autobilling will fail" (usage/autobilling).
- Autobilling checks hourly whether the balance is below the "recharge below" threshold (usage/autobilling).
- Tier upgrades: "applies automatically with no waiting period" (usage/tiers).
- Concurrency: no maximum requests-per-minute limit (usage/tiers, verbatim). Over-concurrency requests are queued (usage/tiers).

## 6. Not stated on the page, and names looked for but not found

- Credit expiry: not stated on the page.
- Minimum credit purchase in the developer portal: not stated on the pricing page (the autobilling minimum above is the only minimum stated).
- Per-model duration ranges and audio flags for most video rows: not stated on the page (only the recipes, multi-shot and a few rows state durations).
- Per-model resolution ranges for image and audio rows: not stated beyond what each row shows.
- Whether Gen-4.5 standard output includes audio: not stated.
- Tier-by-model concurrency mapping: not cleanly recoverable from the text extraction.
- Model names looked for and NOT found on the pricing page: gen4_aleph (the page lists aleph2 and "Aleph 2.0" only). All other requested names were found: gen4.5, gen4_turbo, aleph2, veo3.1, veo3.1_fast, seedance2, seedance2_5, kling_4_5, wan3, happywan, hailuo3, h3_max.

