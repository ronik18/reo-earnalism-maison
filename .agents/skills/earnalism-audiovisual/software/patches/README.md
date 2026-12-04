# R10 film-bundle label contract patch
Root applies `r10-contract.patch` to `contracts/api-contracts.md` and `operations/management/commands/attach_audiovisual_film.py`.
It adds an optional both-or-neither `language` and `ai_translation_label`, which must equal exactly "AI translation".
Old bundles stay valid.
Root has applied it; film_bundle now writes the pair on a derived-language film's unit.
Patches here are for root only; the skill code never reads this folder.
Root applies `r14-promo-contract.patch` to `contracts/` (adds `contracts/promo-draft.md`, the `eav.promo-draft/1` manifest of local promo drafts). Not applied; nothing consumes a draft yet.
Root applies `r15-coordination-rows.patch` to `docs/COORDINATION.md` (rubric proposal, owner-only waiver, promo review per language, one draft set per film named by film index). Not applied.
Root applies `r14b-promo-draft-per-film.patch` to `contracts/promo-draft.md` after `r14-promo-contract.patch` (one draft set per film, named by film index; a title of several films lists them under `films`). Not applied.
