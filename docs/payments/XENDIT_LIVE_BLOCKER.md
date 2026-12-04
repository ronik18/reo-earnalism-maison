# Xendit live invoice and receipt requirements

Prepared 4 December 2026. For the owner's accountant to confirm; not legal advice. Public pages below were opened today. Entity-specific applicability, registration status, rates and private approvals remain unresolved. No code is implemented here.

## Exact current refusal

At main commit `c1c3805d26ef76049fb781affea59afc67a00abf`, `billing/xendit_checkout.py:eligible` calls `xendit.configuration()` and rejects every mode other than `test` with HTTP 503, code `provider_not_enabled`, message “Live Xendit checkout needs the market invoice policy, which is not built.” Credentials or owner approval do not remove this branch. `checkout_data` and `reconcile_payment` also require test mode. A future implementation must review all three paths, not merely remove the eligibility guard.

`XENDIT_TAX` provides inclusive arithmetic and checks registration; it is not an invoice issuance policy. `tax_config` returns only mode/rate, so registration is not carried in the tax snapshot. `order_snapshot_extra` freezes rate/net/tax. Sandbox qualification expects a `SANDBOX-<order UUID>` invoice; that is not a statutory live invoice. Maison remains responsible for the seller's tax documents. No live switch or paid-market change is proposed.

## SG — GST

IRAS distinguishes tax invoices for GST-registered customers from receipts for other customers. A simplified tax invoice may be used up to SGD 1,000 inclusive. Its fields include supplier name/address/GST number, issue date, identifying number, service description, inclusive total and an inclusion statement. Receipts have serial and disclosure requirements. Credit notes identify the original invoice, reason/description, credited amounts and GST; adjustments depend on the reason and tax period. The accountant must confirm whether local, overseas-vendor or another regime applies, whether InvoiceNow applies, and the required customer data and document type for this seller. Do not assume a local-registration rule fits an overseas seller. [IRAS invoicing customers](https://www.iras.gov.sg/taxes/goods-services-tax-(gst)/basics-of-gst/invoicing-price-display-and-record-keeping/invoicing-customers/index).

## PH — VAT

BIR's RMC 77-2024 digest says a VAT-registered seller issues a duly registered VAT invoice for each sale of services regardless of amount. Official receipts are supplementary documents, subject to transitional conversion rules. Thus “PH VAT receipt” alone is insufficient as the requirement. Confirm invoice registration/authorization and electronic-system rules, required issuer/buyer details, serials, VAT presentation and refund adjustments for this entity. The digest does not establish this foreign seller's regime or a complete credit-note design: UNVERIFIED (U06). [BIR RMC 77-2024 digest](https://bir-cdn.bir.gov.ph/BIR/pdf/RMC%20No.%2077-2024%20Digest.pdf).

## TH — VAT

Revenue Code section 86/4 lists tax-invoice heading, issuer identity/address/tax ID, buyer name/address, serial, service description/quantity/value, separately identified VAT and date. It specifies Thai language/currency/numerals subject to permitted exceptions. Section 86/10 describes credit notes for reductions, including original invoice reference, adjusted values and credited VAT. Section 86/13 restricts unauthorized tax-invoice issuance. Accountant must distinguish this seller's applicable regime, including any nonresident electronic-service treatment, language exceptions, branch particulars and electronic issuance requirements. Applicability is UNVERIFIED (U06). [Thai Revenue Department, sections 85–86](https://www.rd.go.th/english/37741.html).

## Accountant decision packet — complete privately for each SG/PH/TH

| Required decision | Private answer |
|---|---|
| Seller entity, incorporation, establishment and customer B2C/B2B regime | OWNER TO FILL |
| Registration status, effective date and authority-issued registration | OWNER TO FILL |
| Taxability, applicable inclusive rate, exemptions and evidence | OWNER TO FILL |
| Invoice versus receipt, required heading, wording and language | OWNER TO FILL |
| Required issuer/buyer fields; collection and retention lawful basis | OWNER TO FILL |
| Issue trigger/date, timezone, time of supply and delivery channel | OWNER TO FILL |
| Serial prefix, sequence scope, reset/year, gaps, corrections, replacements | OWNER TO FILL |
| Currency, displayed net/tax/total and exact rounding rule | OWNER TO FILL |
| Refund/partial-refund/chargeback credit-note rules, references and tax period | OWNER TO FILL |
| Electronic invoice registration, signatures, authority reporting and retention | OWNER TO FILL |
| Accountant-approved sample invoice, receipt and credit note, privately retained | OWNER TO FILL |
| Policy version, approval evidence and unresolved conditions | OWNER TO FILL |

An unregistered seller must not supply a made-up registration or assume zero tax is valid. Current validation requires a non-empty registration; unsupported lawful cases must be reviewed by the integration lane.

## Requirements for a later code change (not implemented)

1. Bind an accountant-reviewed, versioned policy to each market and exact order; preserve issuer, registration, customer facts, inclusive calculation and legal numbering requirements without leaking them to public evidence.
2. Issue the legally correct document only from API-verified payment facts, once under concurrent delivery; preserve immutable snapshots, sequence ownership, artifact hashes and reproducibility. A hosted payment request is not automatically a tax invoice.
3. Define approved refund/credit-note handling, original-document linkage, partial amounts, idempotence, revocation and reporting. Preserve past documents across policy changes.
4. Fail closed for missing/inapplicable policies. Cover market/currency separation, serial collisions, rounding, refund reconciliation, authorization and private artifact access with meaningful tests.
5. Independently qualify the actual API fields, channels and each lawful market document path. A test receipt and checked config are not live tax-document acceptance. Only after a separate owner decision may integration plan a live release.
