# R10 film-bundle label contract patch
Root applies `r10-contract.patch` to `contracts/api-contracts.md` and `operations/management/commands/attach_audiovisual_film.py`.
It adds an optional both-or-neither `language` and `ai_translation_label`, which must equal exactly "AI translation".
Old bundles stay valid.
Root has applied it; film_bundle now writes the pair on a derived-language film's unit.
Patches here are for root only; the skill code never reads this folder.
