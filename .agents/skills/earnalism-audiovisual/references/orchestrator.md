# Orchestrator: the right tool for each shot, one uniform film

The eav skill acts as the orchestrator for films whose shots come from different video models. It
routes each shot to the tool that performs best on that kind of shot, keeps character identity and the
film's look uniform, and stitches every clip into one cut. `software/eav/orchestra.py` holds the
planning and ffmpeg building; `tool-routing.json` holds the ranking. It spends nothing itself.

## The flow

1. **Repair the start frames.** A video model animates exactly what its start frame holds, so every
   shot starts from a picked still whose hands, face, outline and bible marks are right (a Modal
   `edit` job repairs a wrong beard, a floating prop or an extra hand). No repaired still, no clip:
   `orchestra.plan` refuses the shot.
2. **Classify and route.** `kind_of` reads the shot (`acting_face`, `hands_prop`, `two_character`,
   `environment_wide`, `action_motion`, `insert_object`); `route` returns the ranked tools from
   `tool-routing.json`. The comparison that set the ranking: Veo for acting and emotion beats, Kling
   for hands, props, two characters and body motion, Seedance for wide and insert shots and as the
   cheap second choice, Wan and glide as the film's own default.
3. **Plan and price.** `plan` returns one tool per shot, the still's sha256, the credits in each
   currency and the fallbacks, and refuses a plan over a cap. The root agent runs the calls
   (Modal, vidIQ, ElevenLabs) and records each clip with `provenance`.
4. **Judge every clip** at full size on five frames: hands (two, five fingers each, attached), face
   and outline against the still, no floating objects, no new lettering. A failed clip is retaken
   on the same still with a different seed or the next tool in the ranking.
5. **Conform and match the look.** `conform_cmd` brings every clip to 1280x720, 24 fps, silent;
   `look_stats` and `grade_filter` move its mean luma and chroma toward the film's reference frames.
   A clip further than `GRADE_MAX_SHIFT` from the reference is retaken, never graded harder.
6. **Stitch.** `concat_list` and `stitch_cmd` join the clips under the narration and score mix, with
   the hook card first and the animated Earnalism outro last.

## Canva: the whole toolset, used wherever it fits

Canva is not limited to static cards. `tool-routing.json` (`canva`) lists each capability and where it is used:
brand templates and autofill for the hook, title, credits and subscribe end card (a new title or a Bengali or
English version is an autofill, so the start and end stay identical across films); thumbnails with live text and
A/B variants, resized to Shorts, Reels and end-screen sizes; background removal and layer separation on a repaired
still for a parallax push-in; Seedance and H3 Max video clips (`canva-video`, ranked last until a same-shot
comparison lands); motion import; merge, folders and comments for assembly and review. Rules that hold in every
use: the official lockup is an uploaded asset, never redrawn (Canva's generator redrew it on 9 Dec 2026, so read
every design back); Canva's own audio is stripped at conform; Canva use is plan quota, not US$, and each video
generation waits for the owner's approval.

## What stays with the owner

Hosted and other-provider clips (vidIQ, ElevenLabs) enter a film only after the owner has recorded
the provider's terms in `hosted-terms.json` and the film cap and month cap allow it. Until then they
are comparison spikes. Spending past a cap, a new provider or plan, publishing and rights stay with
the owner. Every routing decision and spend is logged in the title's `decisions.jsonl`.

## Identity and ambience rules

- One picked still per shot is the identity anchor; the clip's first frame is checked against it
  (`hosted.drift`).
- A retake changes the tool or the seed, never the still.
- The look reference is two or three frames from the film's own graded stills, not a clip.
- Characters keep the bible's marks in every tool (for example Kailas babu is clean-shaven); a
  clip that adds one is retaken.
