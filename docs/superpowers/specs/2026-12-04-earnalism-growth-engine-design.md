# Earnalism growth engine: design (proposal, awaiting owner approval)

Status: PROPOSAL. Nothing here is built, approved or promised. Written 4 Dec 2026 from the owner's request to work backward
from proven channels. It binds nothing until the owner approves it; the lane that owns `skills/earnalism-audiovisual` builds it.

## Evidence and its limits
- Leads (web search, third-party stats, not verified on YouTube): Sunday Suspense (Mirchi Bangla, reported 3M+ subscribers), Bengali
  Fairy Tales (reported 10.4M subscribers, ~948K average views, mostly children), Sanket Audio Story (reported ~105K subscribers),
  Overly Sarcastic Productions, Storybooth (reported 4.4M), TED-Ed, Kurzgesagt, book-summary Shorts guides.
- Why they win below is **inference** from general knowledge of those formats, not measurement. Nothing was watched or measured.
  The reference pack (owner picks 6-10; files if possible) replaces inference with measured targets.
- No revenue figure is promised or forecast. Pass billing is not live (PADDLE_ENABLED=false); there is no sales data, so the
  content-strategy skill's sales-driven brief cannot run yet.

## Objective and focus (social-strategy)
- One objective: verified signups that become Pass starts (`funnel_report` by campaign already exists). Leading metrics:
  YouTube click-through, average view duration, 30-second retention, subscribers per 1,000 views.
- Primary channel: YouTube (long films + native Shorts). Instagram, Facebook and others stay repurpose-only until YouTube shows
  signal. Named drop: no platform-specific content for them yet.
- Wedge: adult classics as finished audio-drama films in Bengali first, English second: cast voices, a score fitted to the story,
  one story one film, a book as a numbered series. Reason: Sunday Suspense suggests a large Bengali audio-drama audience; the
  English literary-film niche is crowded by commentary channels, narrated drama is rarer. To be checked against the reference pack.

## Format ladder (continuity)
1. Long film or episode (8-15 min, with recap and hook, already in the skill) in a playlist per book.
2. Two native vertical Shorts per film (own cut, not the letterboxed film), each ending on an open loop or "next episode".
3. Fixed weekly slot per language so the audience learns when to return. Cadence is capacity-bound; start with one film a week.

## Packaging protocol (new)
- Per film: 3 titles and 3 thumbnail variants, each with a one-line reason; owner picks. Titles: promise + curiosity in the
  viewer's language; thumbnails: one subject, at most 4 words, legible at 168 px, Bengali glyphs checked. Use YouTube's own
  title/thumbnail test feature where the account has it. No logo on thumbnails (protected logo rule stays).

## Retention plan (new, per film, before shot planning)
- Cold open from the strongest line (first 30 s), a re-hook at each act break, recap only where the episode rail already
  supplies it. Targets are calibrated on the first 10 published videos' YouTube retention curves; no number is claimed proven.

## Measurement loop (channel-and-funnel-quality)
- Weekly read of YouTube Studio exports (CSV first, no API): CTR, average view duration, retention at 30 s, Pass starts per 1,000
  views by video. Vanity fingerprints: high views with short duration and no signups. Under ~10 videos, treat all differences as
  noise. One decision per week: keep, repackage (title/thumbnail), or stop a format.

## Skill changes (lane build list, after approval)
1. `packaging` stage: title/thumbnail options in `make`, owner pick, rubric items for thumbnail legibility and Bengali rendering.
2. Native vertical Shorts route with loop-close, two per film, plus release plan linking to the film and next episode.
3. Retention plan artifact and rubric advisories (hook within first seconds, re-hook spacing).
4. Reference-benchmark pack: measured targets from the owner's videos (cuts/min, hook length, voice-to-music, loudness, captions).
5. Season planner: a book becomes numbered episodes, a playlist and a weekly schedule.
6. Analytics intake: YouTube Studio CSV into a weekly report using the measurement loop above.

## Gates
Owner approves this design; owner picks reference videos; first real run is ঠাকুর্দ্দা, judged against the pack. Spending still
goes through the Modal/ElevenLabs/Colab routes and caps already recorded.
