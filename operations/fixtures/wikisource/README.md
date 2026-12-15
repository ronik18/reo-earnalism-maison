# Pinned Wikisource fixtures

Saved MediaWiki API responses (fetched 29 November 2026) so intake packets can be rebuilt byte for byte
without the network. Fetched with the MediaWiki API (`formatversion=2`), User-Agent `maison-intake/1.0`,
sequential requests at 1.5 s pacing, `Retry-After` honoured on 429, at most 20 revisions per call.

## `<slug>-api-pages.json` (page responses)

Shape read by `api_pages()` in `operations/management/commands/intake_wikisource.py`:
`query.pages[].{title, revisions[0].{revid, timestamp, slots.main.content}, proofread.quality}`.
Pages were fetched by `revids=` (`prop=revisions|proofread`, `rvprop=ids|timestamp|content`, `rvslots=main`),
so the wikitext is exactly the recorded revision.

Earlier Bengali packets (13): apad, atithi, didi, kshudhita-pashan, madhyabartini, manbhanjan, megh-o-roudra,
nishithe, pratihingsa, prayashchitta, samapti, shasti, thakurda. Revision ids come from `books[slug].scan_pages`
in the packet's clearance record (`docs/evidence/publication-clearance-<slug>-draft.json`; kshudhita-pashan from
`publication-clearance-kshudhita-pashan.json`). Every page's revid and page number equal the clearance record.

`proofread.quality` is overwritten with the `quality` recorded in the clearance, because the API returns the
page's current quality, not its quality at that revision.

Not included (ruling F1): `bicharak` (its clearance has no `scan_pages`; the packet was not built by
`intake_wikisource`), `kshudhita-pashan-en` (a translation, never produced by `intake_wikisource`) and the
duplicate `kshudhita-pashan` draft clearance (same scan pages as the approved one).

New Aesop sets (current revisions of the Wikisource pages, with the proofread quality as the API returned it;
the revids below were recorded on 28 November 2026 and re-fetched by id):

- `kathamala-1877-api-pages.json`: scan pages 1-91 of the 1877 Vidyasagar কথামালা (36 pages at level 4, 55 at level 3).
- `townsend-routledge-api-pages.json`: scan pages 1-204 of Townsend, Three Hundred Aesop's Fables (192 at level 4, 12 at level 0).

## Other records

- `kathamala-1877-index.json`: Index page (`নির্ঘণ্ট:কথামালা - ঈশ্বরচন্দ্র বিদ্যাসাগর (১৮৭৭).pdf`), revid 1900460; the Bengali source record.
- `townsend-routledge-index.json`: Index page (`Index:Three hundred Aesop's fables (Townshend).djvu`), revid 11886800; its `oldid` is the Townsend `--source-ref` (ruling F2).
- `townsend-routledge-work.json`: `action=parse&page=Three Hundred Æsop's Fables&prop=wikitext|revid`, revid 15954086; the contents list has 313 entries.

Kabuliwala (fetched 12 December 2026, same client rules; current revisions, proofread quality as the API returned it, all level 4):

- `kabuliwala-api-pages.json`: scan pages ১৮৮-১৯৮ of `গল্পগুচ্ছ (প্রথম খণ্ড).djvu` (Visva-Bharati, new edition Bhadra 1353 BS, reprint Chaitra 1357 BS), transcluded by the work page `গল্পগুচ্ছ (প্রথম খণ্ড)/কাবুলিওয়ালা` revid 1990818 (the `--source-ref` oldid). The Index page (revid 1712030) carries no publisher metadata; the edition comes from scan page ২ (revid 1984057).
