# Translations of the live titles (23 December 2026)

Owner request: translate every live title into the other language, have it examined by the strictest critic, then go live. Standard: docs/TRANSLATION_STANDARD.md. Nothing here is approved or published.

## What is packaged

| Edition | Source | State | Critic score | Cover |
|---|---|---|---|---|
| atithi-en, madhyabartini-en, manbhanjan-en, megh-o-roudra-en, nishithe-en, pratihingsa-en, prayashchitta-en, samapti-en | Bengali packets | new drafts | 100 | new, design approved |
| the-selfish-giant-bn | the published English text (library/intake/the-selfish-giant) | new draft | 100 | new, design approved |
| bicharak-en, apad-en, didi-en, shasti-en, thakurda-en | Bengali packets | 4 December drafts revised | 100 | approved 3 December (see below) |
| kshudhita-pashan-en | live and approved | unchanged; a revision is proposed in translation-reviews/kshudhita-pashan-en/proposed-source.json | 100 (the proposal) | unchanged |

Reviews and translator's notes are under docs/evidence/translation-reviews/<edition>/.

## How the scores were reached

The critic is an AI reviewer, not a human literary expert. Each title had up to three rounds. In most cases the final 100 came after the critic's own suggested wording was applied and the same critic rechecked only the changed places; it is not a fresh, independent reading.

## New covers

Made on the owner's instruction of 23 December ("Generate the nine covers"); the owner then approved the designs ("Keep all nine covers"). Each front is a Krea 3 illustration without text, made on the owner's ElevenLabs plan (nine images, 675 credits), with the title, author, translation label and imprint added in code. Each back is drawn in code with a line from the translation and its summary. Files and hashes: library/intake/<edition>/front.jpg, back.jpg and cover_provenance.json (status OWNER_APPROVED_DESIGN). Publication still needs each cover and clearance approved on the Monday page.

## For the owner to check

- **Back covers.** The approved back covers of apad-en, thakurda-en, didi-en and shasti-en carry the descriptions written on 3 December. The descriptions here are rewritten. The old ones for apad-en (the boy never becomes one of the household) and thakurda-en (the trick is one irritated neighbour's, not a scheme to protect his pride) do not match the stories. The covers are unchanged; re-rendering them needs a new cover approval.
- **ঠাকুর্দ্দা, paragraph 56:** জানতুম very probably lost a না. Read as "I never knew". The film files carry the old wording.
- **নিশীথে:** text is missing after যেমন in paragraph 10 (check the scan); গায়ে in paragraph 94 is read as দ্বারে.
- **ক্ষুধিত পাষাণ:** paragraphs 16, 20, 36 and 39 have uncertain source readings. The live English text uses "chamar"/"untouchable" wording that reads as caste terms; only the proposal changes it.
- **মধ্যবর্ত্তিনী:** কেও (paragraph 2), the first শৈলবালা in paragraph 78, উহার (paragraph 99).
- **সমাপ্তি:** paragraph 120 যে is probably a misprint for সে, and line 121 is uncertain (check the scan).
- **মানভঞ্জন:** paragraph 2 calls the heroine ষোড়শী (sixteen) in a sensuous, not explicit, description. Adults-only catalogue; the owner's call whether that matters.

## To publish

Each edition needs the owner's approval of its clearance record and its cover pair on the Monday page. After deployment, `manage.py queue_intake_packets` queues the drafts on the production review page.
