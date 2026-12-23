# Translation standard: every title in both languages

Owner instruction, 22 December 2026:

> Ensure that every new Bengali book should be translated to English in the best possible manner keeping the overall story/content meaning and context in tact and vice versa. It should remain followed for the lifetime.

This is a standing rule. It applies to every title taken in from this date and stays in force until the owner changes it in writing. The sections below are the integration line's working method for meeting it. They add no new approval and remove none.

## What every new title gets

- A new Bengali title gets an English edition. A new English title gets a Bengali edition.
- The translation packet is drafted in the same production cycle as the original's intake, and the pair publishes together.
- Each edition has its own clearance record. Since the owner's instruction of 23 December 2026 neither waits for a person's approval: the pair publishes once the Literature & Art Critique has scored both manuscripts 100.
- The Bengali titles already live without an English edition follow the order in [the monthly plan](superpowers/plans/2026-12-03-english-editions-monthly-plan.md). The Selfish Giant has no Bengali edition yet and joins that queue.

## What "meaning and context intact" means here

1. **The whole work.** No summary, abridgement, omission, addition, modernised retelling or softening. Every paragraph of the source has exactly one paragraph in the translation, of the same kind (heading, paragraph, verse, note). The intake command already checks this.
2. **Sense before words.** Idioms, proverbs and humour are carried by what they mean and how they land, not word for word. Tone, register and irony are kept: a formal narrator stays formal, a village voice stays a village voice.
3. **Its own time and place.** Period, setting, kinship terms, forms of address, food, dress, measures and institutions stay as the author wrote them. A term with no equivalent is kept in transliteration with the lightest gloss the sentence can carry. Nothing is relocated or updated.
4. **Names.** People and places are spelled one way through the whole edition, and the same way across editions of the same author.
5. **Verse stays verse.** Line breaks are kept. Meaning comes first, then rhythm.
6. **The source is never altered.** Where the source has an evident misprint, the translation renders what was clearly meant and the paragraph is listed in the review notes. Where a reading is uncertain, the literal reading is kept and listed.
7. **From the original only.** The translation is made from the cleared source text itself, never from another translation, a summary or memory of the story.

## How each translation is checked before it is queued

1. Translate from the cleared source packet.
2. Read the source and the translation side by side, paragraph by paragraph, in a separate pass from the one that wrote it. Check each item above, and that nothing is left in the source language.
3. Run the automatic checks: paragraph count and kinds equal, no untranslated text left, names consistent, the source packet unchanged.
4. Write the review notes: every misprint reading, every uncertain line, every term kept in transliteration.
5. The critic scores the original against its cited printed edition and the translation against this standard. Only 100 on both is an approval; record it in the translation packet's `critic_approval.json` with the sha256 of both texts and both review files.
6. Build the packet with `manage.py intake_translation` before step 5; `manage.py publish_cleared_editions` publishes the approved pair.

## What does not change

- Every translation is its own exact edition. It needs its own clearance record across every active region in `contracts/publication-policy.json`. A clearance of the original does not clear its translation.
- The label is "AI translation", or "Translated with AI, edited by {name}" when a named person revised it.
- A title whose rights do not allow a translation to be made or published is held and reported to the owner. It is not translated around the gap.
- Text translation is done in session and adds no spend. Covers, narration and film stay inside the existing caps and the owner's approvals.
- Adults only, six active regions, and the approved design all stand.
