# Link-free social weeks (public-site switch, 12 Dec 2026)

The owner approved 2026-W51, W52, W53 and 2027-W01 on 29 Nov 2026 with title links and
`#theearnalism`. The website then stayed unnamed in public until launch
(contracts/public-site.json, `website_public: false`), so these weeks were rebuilt here by `esm week`
with the same titles, quotes, post ids, days and platforms, and with no link line, no `link` field,
no `#theearnalism`, and an "Earnalism" quote-card footer.

**Replaced, 12 Dec 2026.** The owner approved the replacement ("Yes, approved, replace them with the
link-free weeks."). The link-free weeks now live in `production/social/<week>/` with new
`approval.json` files bound to their `posts.json`. The 29 Nov batches with links are kept unchanged
in `production/social/archive/2026-11-29-with-links/<week>/` and must not be posted while the
website is hidden.
