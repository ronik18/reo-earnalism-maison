# SKILL_CAPABILITY_MATRIX (2 Dec 2026)

Rule: cherry-pick, do not aggregate. "Callable" means a tool this session can actually invoke; "guidance" means the skill only supplies
procedure. Cost classes: 0 = already owned or free tier, $ = spends credits against a cap. Nothing here authorises new spend.

## Production capabilities (earnalism-audiovisual routing)

| Capability | Status | Callable? | Cost | Quality / fit | Licence / risk | Route |
|---|---|---|---|---|---|---|
| ElevenLabs speech (Eleven v3/v4), transcription (ASR) | Verified in use (ঠাকুর্দ্দা) | Yes, MCP and API | $: 441,650 credits/month (Creator) | Best Bengali emotion we tested; ASR checks catch word errors | Commercial use on paid plan; no cloning without consent; moderation can block violence | Narration, cast; stays the default |
| FLUX.1-schnell stills (Colab / Modal) | Verified in pipeline | Via Colab notebooks, Modal workflow | 0 in Colab CU (100/month), Modal US$42.50/month cap | House style, positive-only prompts, shot scoring | Apache-2.0; no negative prompt | Stills; default for every shot |
| Wan 2.2 TI2V-5B clips + depth | Verified in pipeline | Colab, Modal | CU / US$ within caps | Short animated beats only (R12 caps per scene) | Open licence | Only shots the plan marks as motion |
| ACE-Step score + `mix.py` ducking, VCSL bed | Verified in pipeline | Colab, local | CU; VCSL free | Scene-matched stems, peak silence, -16 LUFS | Open licence; log licences per cue | Score for every scene; VCSL fallback |
| FFmpeg, numpy, OpenCV (assembly, retouch, glide) | Verified | Local | 0 | Deterministic, free | Open | All assembly, captions, touch-ups |
| ElevenLabs image / video generation | Available (MCP) | Yes | $ credits, not in ledger | Unproven for our style | Check commercial terms per model | NOT in the default route; test on one scene before any use |
| Canva / Adobe / Figma MCP | Available | Yes | Plan-included | Thumbnails, carousels, quote cards, logos | Protect official logo pixels | Social derivatives, covers, thumbnails (S1 items 3 and the reel cards) |
| Hugging Face MCP | Available | Yes | 0 | Model and dataset lookup | Check each card's licence | Research and model cards only |
| Remotion (skills: remotion-*) | Guidance | Skill text; run via Node locally | 0 | Strong for programmatic explainers, diagrams, captions | MIT-style source licence; company licence terms apply above team size: check | Knowledge-series explainers, chart and diagram scenes (candidate for `eav make` P3), replaces paid video for diagram scenes |
| kling, luma, veo-3, runway, hyper-marketing video, animatedwebs, ai-video-editor | Guidance only here; the providers are not connectable this session (proxy 403) | No | $$ per second of video | Premium visuals | Per-provider commercial terms | FLAGSHIP tier only, per scene, with a measured gain over the free stack and the owner's spend authority. Not adopted. |
| social-media-skills (hook-writer, lead-magnets, x-growth, caption/reels) | Guidance | Skill text | 0 | Copy and funnel structure | Platform policies; AI label rules | Marketing copy for the first films; no spend |
| small-business:ad-manager, growth-pulse, hyper-marketing:ad-creative-generation | Guidance | Partly needs ad-account connectors (not connected) | Ad spend $$ | Paid acquisition | Real advertising spend needs the owner's authority | Not used until a paid-ads budget is approved |
| vidiq (video ideas, trends, retention) | Skill present; account needs authorising | Not tested | Plan-included | Title and packaging research | n/a | Optional, after the first film exists |
| deep-research | Skill present | Yes | Token-heavy | Evidence gathering | n/a | Only for decisions where the value beats the cost (diaspora and licensing pricing) |

## Routing rule (what `eav make` should do per scene)

1. Reuse an existing asset (hash match) before generating anything.
2. Diagram, chart, text-on-screen or knowledge-series scene: programmatic (Remotion/FFmpeg), cost 0.
3. Narrative scene: FLUX still + glide (the default); Wan clip only where the plan marks motion.
4. Premium generative video: only in FLUX/Flagship tier, one scene at a time, after a side-by-side proves a gain, and only with spend authority.
5. Every provider sits behind an adapter with a fallback; narration fallback is a second ElevenLabs model or the Parler route (already supported).

## Gaps found

- No callable premium video provider this session: flagship-tier work cannot be validated yet. Not a blocker: the free stack carries the base case.
- ElevenLabs image/video spend is not in `elevenlabs-ledger.json`; add it before any use.
- Remotion is not installed in the repo (no `remotion` dependency): installing it is a decision for the P3 diagram-scene work, not now.
