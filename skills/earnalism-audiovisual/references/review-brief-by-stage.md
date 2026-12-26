# Review brief by stage (given to every independent reviewer)

What only judgement can test. `eav film-check --stage <stage>` runs first and covers bytes, names, counts and paint
boxes; a pass there says nothing about the items below. Give the reviewer the section of the stage, the frames before
the maker's notes, and no maker figures or claims (PI-0170). The reviewer writes the full sha256 of every clip accepted.
Source ids are the production-intelligence ledger's; an item marked proposed is a question to ask, not a proven rule.

## picture
- Does the pose come from a drawing that holds it? After two failed repaints of one still, ask for a new picture (PI-0167).
- Coverage, tone and limbs of a lying or grieving figure: full covering, face-down reading, the followed text (PI-0169, proposed).
- Does each action or feeling shown match the followed source text (PI-0171)?
- Faces, teeth, eyes, hands, outlines at full size; an unseen item is unassessed, never ok (LR-009, anomaly-review.md).
- Lettering on walls, maps and charts; logo, caption and lettering legibility.

## clip
- Is any caption, label, title, chart text or lettering, however faint, under the top-right watermark area in any frame
  (LR-037)? `watermark_clear` misses faint, fading, low-contrast and small text.
- Judge a painted figure on every frame of its motion, not on the first and last (PI-0168).
- Indic captions: shaping of conjuncts and vowel signs, by a native reader (PI-0173).
- A word's sync: has a person heard where it falls? A recogniser's time alone is not evidence (PI-0174, proposed).
- Before asking for any on-screen change, read the frozen contract's tag and caption rows for the shot (PI-0213).
- At 390 px wide: every label legible; no line or glow through a text box; no watermark leaving and returning inside one
  shot without need; chart values below zero scaled; panels do not jump (PI-0219).
- In every reveal frame: no box or bar before its words; every arrow colour keyed; a dimmed state visibly dim (PI-0232).
- Ask for every fault seen in a redone shot, not only whether the named one is fixed (PI-0233).
- Is every label shared with the neighbouring shot the same on both sides of the cut (PI-0236)?
- Could a schematic over a globe be read as a claim about real places (PI-0237)? Does a drawn rotation turn about the
  axis, the right way (PI-0238)?
- Do diagrams match the film's best shots; no empty placeholders; arrows read as the direction meant (PI-0218)?
- A text card: words against seconds at full brightness, and cap height on a phone (PI-0217).
- Does every frame decode, not only count as a packet (PI-0221)?
- Does a panel's edge cross a label that appears later in the shot (PI-0222)?
- Does a label or box ever drop and return, or does an added line crowd the text beside it (PI-0223, PI-0224)?
- Is any label smaller than in the version before (PI-0225)?

## handoff
- Were the frames either side of the replaced span looked at, not only the delivered files (PI-0181)?
- Has the receiver confirmed the sha256? A local match is not a delivery (PI-0179).
- Before a maker gets a review's suggested fix, does the frozen contract's scene allow it (PI-0220)?

## assembly
- Review the original pictures in context, not only the repairs (PI-0180).
- Does any replaced span expose an old picture or end short of the next original cut (PI-0175)?
- Brightness step at every join; fix the region, not the whole grade (PI-0177); plan neighbours of a locked photograph (PI-0178, proposed).
- Overlays: is a drawn orbit or ring true to the view's geometry (PI-0172)?
- What was switched off or overridden to get each pass? Say it beside the pass (PI-0214).

## master
- The whole film in real time with sound and captions; anything not watched or heard is named as not inspected.
- On the watermarked master: no text under the mark in any frame, fades included (LR-037, mandatory); a mark left off
  is left off only where text needed it, and the end logo video carries none.
- Every finding of earlier stages classed FIXED, OPEN, REGRESSED or UNTESTED.
- Any audio byte change since the audio review drops that review; compare encoded packets, not only decoded PCM
  (PI-0215, PI-0216).
- Any long stretch of text alone, or a style jump between diagram and rendered shots (PI-0218)?
