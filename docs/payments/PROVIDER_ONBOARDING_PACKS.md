# Provider onboarding packs

Prepared 4 December 2026 for owner review; no attestation or approval is recorded.

Keep this committed copy blank. Complete a private copy outside Git. Never put credentials, identity documents, legal names, addresses, tax numbers, bank details, personal details or staff identifiers in Git, PRs, logs or chat. Credentials go only through Claude's secure credential form; personal and tax records stay in the owner's private finance process. The fields below describe shape, not usable configuration.

Scope: IN, US, GB, SG, PH, TH only. Paddle: US and GB only. BR, MY, ID deferred; UAE and Mainland China out of scope. No live approval, paid-market change or end of free access is requested by these documents.

Public references below were opened 4 December 2026. These are preparation lists, not completed applications. Only the owner signs in, submits identity material, accepts terms or attests facts. Keep every checkbox unchecked until the owner completes it privately. Actual requested documents depend on entity type and incorporation country; no merchant eligibility is presumed.

## Razorpay — IN

- [ ] Select the actual entity type and gather its registration and constitutional documents where applicable; owner identity, signatory authority and address proof; business PAN and bank account/IFSC. The requirements differ for individuals, proprietorships and incorporated entities; use the matching public table. [RKYC](https://razorpay.com/docs/payments/business-types-kyc-documents)
- [ ] Keep bank-verification evidence ready if requested; do not upload it here. [RKYC](https://razorpay.com/docs/payments/business-types-kyc-documents)
- [ ] Prepare the website URL and privately confirm its approval status before seeking live keys. [RKEY](https://razorpay.com/docs/payments/dashboard/account-settings/api-keys)
- [ ] Prepare clear product, pricing, delivery, contact, refund, terms and privacy disclosures. Exact Razorpay policy-page checklist and expected-volume fields: UNVERIFIED (U03); confirm in the owner's onboarding workflow, without this agent accessing it.
- [ ] Record likely sales count, average transaction amount and monthly volume privately. Mandatory status of these volume fields: UNVERIFIED (U03).

## Paddle — US/GB only

- [ ] Prepare business registration and ownership breakdown, if applicable to the entity. [PBIZ](https://www.paddle.com/help/start/account-verification/what-is-business-verification)
- [ ] Owner prepares government ID, address evidence and any liveness step if asked; do not treat a director ID as universally sufficient. [PID](https://www.paddle.com/help/start/account-verification/what-is-identity-verification)
- [ ] Prepare HTTPS domain with product description, pricing, deliverables, accessible terms, refund and privacy pages, and company/brand identification in terms. [PDOMAIN](https://www.paddle.com/help/start/account-verification/what-is-domain-verification)
- [ ] Resolve the subscription/prepaid mismatch before product submission. Do not submit the no-renewal copy below for the existing Paddle offers. Local evidence: `billing/market_pass.py` and `templates/web/includes/market_offer.html`.
- [ ] Prepare private settlement bank information and expected volumes. Exact Paddle bank-evidence and volume requirements for this entity: UNVERIFIED (U04).
- [ ] Owner reviews merchant-of-record terms, refund obligations, tax handling and product acceptability; none accepted here. Live and sandbox catalog/credentials are separate. [PLIVE](https://developer.paddle.com/build/go-live-checklist/)

## Xendit — SG, PH, TH

- [ ] Establish entity eligibility by incorporation country, business model, settlement country and channels. Public verification is country-specific; it does not establish three separately approved accounts or guarantee this entity can sell in all three markets. [XVERIFY](https://docs.xendit.co/docs/verifying-your-account)
- [ ] Prepare incorporation/registration, ownership, director or authorized representative identity and authority documents in a private pack. The embedded country document tables were verified with browser automation on 4 December 2026; see the country packs below. Actual applicability to Maison remains owner-only. [XSG](https://docs.xendit.co/v1/docs/singapore-and-others-business-documents) [XPH](https://docs.xendit.co/v1/docs/philippines-business-documents) [XTH](https://docs.xendit.co/v1/docs/thailand-business-documents)
- [ ] SG: owner confirms permitted seller entity, SGD settlement and actual hosted-invoice channels. Eligibility/channel support: UNVERIFIED (U02). [XSG](https://docs.xendit.co/v1/docs/singapore-and-others-business-documents)
- [ ] PH: owner confirms permitted entity and PHP settlement. The rendered page, updated 4 December 2026, now says individual and sole-proprietor applications are not accepted; this supersedes the older fetched sub-account wording. Maison entity eligibility remains UNVERIFIED (U02). [XPH](https://docs.xendit.co/v1/docs/philippines-business-documents)
- [ ] TH: owner confirms permitted entity and THB settlement. The rendered page, updated 4 December 2026, now says individual applications are not accepted; this supersedes the older fetched sub-account wording. Maison entity eligibility remains UNVERIFIED (U02). [XTH](https://docs.xendit.co/v1/docs/thailand-business-documents)
- [ ] Prepare address and settlement-bank proof, website/policy URLs, product description and expected sales/volumes. Country address-document requirements are now listed below. Exact settlement-bank, policy, product and volume fields for this entity remain UNVERIFIED (U05).
- [ ] Owner confirms each requested channel in Payment Channels. Test availability can have partner/regional constraints; do not promise cards, PayNow, GCash, Maya or PromptPay for these hosted invoices. [XSETUP](https://docs.xendit.co/docs/payments-integration-setup)
- [ ] Provide accountant-confirmed tax facts privately; finish [live blocker](XENDIT_LIVE_BLOCKER.md) before any later live qualification.

## Browser-verified Xendit document packs — 4 December 2026

These public document tables were read inside their rendered embedded frames. They describe incorporation categories, not proof that Maison is accepted. The owner alone supplies and submits documents; every checkbox remains blank.

### SG-incorporated company

- [ ] Prepare a recent ACRA profile (within three months), director/officer particulars, authorized-person ID and liveness verification, and business proof.
- [ ] Prepare ownership structure and beneficial-owner ID/residency evidence. The published table uses a greater-than-20-percent corporate-owner chart threshold and a 20-percent-or-more beneficial-owner ID threshold; do not silently substitute another country's threshold.
- [ ] Prepare recent residency evidence where the ID omits an address, following the applicable person's row.

[Public SG and foreign-incorporation document tables](https://docs.xendit.co/v1/docs/singapore-and-others-business-documents).

### Other country of incorporation

- [ ] Prepare corporate registration, current directors/officers/owners documentation, representative authority, corporate-purpose/incorporator documents and an ownership chart. The foreign table identifies beneficial owners at 25 percent or more.
- [ ] Prepare owner/signatory ID and residency evidence, liveness verification, and any applicable business licence. Owner confirms which incorporation category Xendit actually applies.

[Public foreign-incorporation table](https://docs.xendit.co/v1/docs/singapore-and-others-business-documents). Do not assume an India-incorporated seller must supply an ACRA profile merely because its customers are in SG.

### PH-incorporated company

- [ ] Prepare articles of incorporation, SEC certificate, current or previous-year GIS with beneficial-owner information (or the listed SEC ownership alternative), and BIR Form 2303.
- [ ] Prepare notarized corporate authority for the representative, unexpired accepted ID and liveness verification.
- [ ] Prepare business-address evidence when the operating address differs from registration, and representative-address evidence where the ID lacks it. The business-address table specifies evidence within three months.
- [ ] Confirm entity eligibility first: individual and sole-proprietor applications are currently excluded by the page's 4 December update.

[Public PH document table](https://docs.xendit.co/v1/docs/philippines-business-documents). This is preparation for the applicable company category, not a claim that Maison is PH-incorporated.

### TH-incorporated company

- [ ] Prepare a recent DBD/company registration document and shareholder list (BOJ5/HS2), using the prescribed director signatures, certified copies and company-seal conditions. The table specifies documents within three months and at least three months of business operation.
- [ ] Prepare authorized-person/director IDs, applicable recent residence evidence and liveness verification; prepare business-address evidence if operating and registered addresses differ.
- [ ] Confirm eligibility first: individual applications are currently excluded by the page's 4 December update.

[Public TH document table](https://docs.xendit.co/v1/docs/thailand-business-documents). Requirements are category-specific; owner confirms the actual accepted documents without submitting anything through this PR.

## Draft product description — owner review only

For the 30-day prepaid offer (SG/PH/TH, and only an India 30-day offer whose terms have been confirmed):

> Maison Pass provides adults aged 18 or over with prepaid access to eligible reading and audio content for 30 days. This is a one-time purchase with no automatic renewal and no recurring payment mandate. Availability follows the account's supported territory and the content rights available there. The inclusive total and currency are shown before payment.

Owner's product-copy decision: OWNER TO FILL.

Evidence: `billing/xendit_pass.py` sets 2,592,000 seconds, reader/audio formats and `one_time_pass`; `billing/founding.py` also has a separate annual prepaid offer. `templates/web/pass.html` and `templates/web/includes/founding_offer.html` distinguish free/reference pricing and prepaid India access. These drafts do not promise film access, ownership, downloads, all titles in every territory, or annual access for a 30-day payment.

Paddle exception: current `billing/market_pass.py` creates monthly/yearly `pass_subscription` offers; the qualification command tests subscription cancellation and renewal evidence. This draft cannot truthfully describe those offers. The owner must resolve the intended product with the integration lane before public/provider use. No architecture or code change is made here.

## Draft refund text — owner review only

> To request a refund, sign in and use the refund request for your purchase in the product's billing area. Your request is reviewed by authorized staff under the applicable policy and consumer rights. Submission is not an automatic refund or a promise of approval. The product shows the request status. A processed full refund removes the corresponding paid entitlement. Provider processing may complete after the request is approved.

Owner-approved eligibility/window, exceptions, response commitment and regional statutory wording: OWNER TO FILL.
Owner-approved public refund-policy URL/version: OWNER TO FILL.

Do not publish a guessed refund window or turnaround guarantee. `billing/services.py:request_refund` creates a proposal against captured/unreserved funds; `approve_refund` requires `billing.approve_refund`. Paddle refunds are full-only in this flow; `billing/refunds.py` waits for provider-confirmed processing. There is no universal day-based refund eligibility window in `request_refund`. Local transport restrictions do not replace mandatory consumer rights. The policy must distinguish refunds from Paddle subscription cancellation.
