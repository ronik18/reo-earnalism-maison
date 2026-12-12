# Link-free social weeks (public-site switch, 12 Dec 2026)

The owner approved 2026-W51, W52, W53 and 2027-W01 on 29 Nov 2026 with title links and
`#theearnalism`. The owner has since decided the website stays unnamed in public until launch
(contracts/public-site.json, `website_public: false`). These are the same weeks rebuilt by
`esm week` with the same titles and quotes, and nothing else changed:

- no "বিনামূল্যে পড়ুন: <link>" line and no `link` field;
- `#theearnalism` dropped (the brand tags are `#earnalism #learnalism`);
- the quote-card footer reads "Earnalism" (cards in private R2, see each `cards/.media.json`).

Post ids, days, platforms, kinds, quotes and the opening copy match the approved batches.
They are drafts: nothing here is approved until the owner approves each week
(`esm.cli approve --batch production/social/hidden-site/<week> ...`). The approved batches
in `production/social/<week>/` are kept unchanged.
