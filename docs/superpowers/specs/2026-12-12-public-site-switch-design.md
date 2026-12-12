# Public-site switch: hide the website address until launch

Date: 12 December 2026. Status: draft for the owner's approval.

## Intent

The owner wants to release the films and audiobooks free on YouTube, Spotify, Kuku FM, Amazon and similar platforms,
measure how much people like them, and only then launch theearnalism.com, with a trailer on social media and paid
premium access for new titles. Until that launch, no public video, image, caption or description may carry the
website's address or a link to it. The Earnalism brand stays everywhere: the logo video, the watermark, the name,
"Where Learning Becomes Earning" and the Subscribe appeal.

## Goals

- One setting, `contracts/public-site.json` (`"website_public": false`), read by the film tools (eav) and the
  social tools (esm) before they make anything public.
- While it is false:
  - the subscribe end card shows "সাবস্ক্রাইব করুন" and the Subscribe button, without "· theearnalism.com";
  - quote cards carry "Earnalism" in the footer, not the address;
  - social copy has no "Read free: https://theearnalism.com/…" line and no #theearnalism tag
    (#earnalism and #learnalism stay);
  - YouTube descriptions and reel captions carry no website link.
- A guard: while the switch is false, any public card, caption or description containing "earnalism.com" is
  refused with the offending text named, instead of written.
- When the owner flips it to true at launch, the address returns on everything made afterwards, with no other edits.

## Already-made public material

- Thakurda: re-render the subscribe end card without the address (local, free; the subscribe-pointer animation
  reads the switch) and rebuild the film's ending and the 1080p live deliverable. The spoken welcome and appeal
  never say the address, so no narration changes.
- Bicharak: regenerate the YouTube description, links and reel caption with the switch off.
- Social week plans: regenerate the weeks not yet posted (2026-W51 onward); weeks already past stay as history.
- Brand trailer: its narration says the address. It is a launch asset: kept unpublished until launch, not re-voiced.

## Non-goals

- No change to the website itself, the logo pixels or the watermark.
- No uploads or platform accounts (publishing stays with the owner).
- Platform release packages and the liking scorecard are separate pieces of work, designed next.

## Anti-goals

- The logo or watermark altered.
- The address leaking through a path the switch does not reach (the guard exists to catch this).
- The address lost at launch (it stays in the switch file, ready to return).

## Approaches considered

- A. One public-site switch read by every tool, plus the guard. Chosen by the owner, 12 Dec 2026.
- B. Edit each of the five places by hand. Rejected: later tools could add the address back, and launch day would
  need the same hunt again.

## Left to the builder

- The exact reading code in eav and esm, the guard's placement (at write time of each public text or card),
  and the tests for both switch states.
- Keeping the `.agents` skill mirror in step and logging the decision in each affected title's decisions.jsonl.
