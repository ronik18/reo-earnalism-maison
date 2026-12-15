# Payments owner worksheet

Prepared 4 December 2026 for owner review; no attestation or approval is recorded.

Keep this committed copy blank. Complete a private copy outside Git. Never put credentials, identity documents, legal names, addresses, tax numbers, bank details, personal details or staff identifiers in Git, PRs, logs or chat. Credentials go only through Claude's secure credential form; personal and tax records stay in the owner's private finance process. The fields below describe shape, not usable configuration.

Scope: IN, US, GB, SG, PH, TH only. Paddle: US and GB only. BR, MY, ID deferred; UAE and Mainland China out of scope. No live approval, paid-market change or end of free access is requested by these documents.

Read [review findings](REVIEW_FINDINGS.md) before signing. In particular, do not describe Paddle's existing subscriptions as a no-renewal Pass.

Provider dashboard routes below were checked where possible against the linked public pages on 4 December 2026. No authenticated dashboard was opened. “Private record” means an owner/accountant decision, not a provider dashboard value. “No setting” is intentional: do not invent a config key for an operational decision.

## 0. Decisions

| Field | Private answer | Why needed | Exact format / example shape | Where found; public reference | Config destination |
|---|---|---|---|---|---|
| D-IN: IN approved price and term | OWNER TO FILL | Owner approves the charged product and inclusive total | INR; positive integer minor units; explicit term; separate month/year decisions for IN/US/GB | Private pricing decision; no provider dashboard source | `XENDIT_PASS_PRICES` for SG/PH/TH; `PADDLE_PRICE_IDS` plus fixed `billing/market_pass.py:SPECS` for US/GB; fixed `billing/founding.py:SPECS` for IN. No env price override for IN/US/GB |
| D-US: US approved price and term | OWNER TO FILL | Owner approves the charged product and inclusive total | USD; positive integer minor units; explicit term; separate month/year decisions for IN/US/GB | Private pricing decision; no provider dashboard source | `XENDIT_PASS_PRICES` for SG/PH/TH; `PADDLE_PRICE_IDS` plus fixed `billing/market_pass.py:SPECS` for US/GB; fixed `billing/founding.py:SPECS` for IN. No env price override for IN/US/GB |
| D-GB: GB approved price and term | OWNER TO FILL | Owner approves the charged product and inclusive total | GBP; positive integer minor units; explicit term; separate month/year decisions for IN/US/GB | Private pricing decision; no provider dashboard source | `XENDIT_PASS_PRICES` for SG/PH/TH; `PADDLE_PRICE_IDS` plus fixed `billing/market_pass.py:SPECS` for US/GB; fixed `billing/founding.py:SPECS` for IN. No env price override for IN/US/GB |
| D-SG: SG approved price and term | OWNER TO FILL | Owner approves the charged product and inclusive total | SGD; positive integer minor units; explicit term; separate month/year decisions for IN/US/GB | Private pricing decision; no provider dashboard source | `XENDIT_PASS_PRICES` for SG/PH/TH; `PADDLE_PRICE_IDS` plus fixed `billing/market_pass.py:SPECS` for US/GB; fixed `billing/founding.py:SPECS` for IN. No env price override for IN/US/GB |
| D-PH: PH approved price and term | OWNER TO FILL | Owner approves the charged product and inclusive total | PHP; positive integer minor units; explicit term; separate month/year decisions for IN/US/GB | Private pricing decision; no provider dashboard source | `XENDIT_PASS_PRICES` for SG/PH/TH; `PADDLE_PRICE_IDS` plus fixed `billing/market_pass.py:SPECS` for US/GB; fixed `billing/founding.py:SPECS` for IN. No env price override for IN/US/GB |
| D-TH: TH approved price and term | OWNER TO FILL | Owner approves the charged product and inclusive total | THB; positive integer minor units; explicit term; separate month/year decisions for IN/US/GB | Private pricing decision; no provider dashboard source | `XENDIT_PASS_PRICES` for SG/PH/TH; `PADDLE_PRICE_IDS` plus fixed `billing/market_pass.py:SPECS` for US/GB; fixed `billing/founding.py:SPECS` for IN. No env price override for IN/US/GB |
| D-MARKETS: Proposed market order, for review only | OWNER TO FILL | Owner decides sequencing | Ordered subset of IN, US, GB, SG, PH, TH; no default answer | Private decision | No change authorized; eventual decision relates to `MAISON_PAID_MARKETS` |
| D-FREE: Desired free-access end decision, held | OWNER TO FILL | Owner decides timing | ISO 8601 date/time with offset, or HOLD | Private decision | No change authorized; relates to env `MAISON_FREE_ACCESS` / Django `FREE_ACCESS_ENABLED` |
| D-REVENUE: India refund reporting decision | OWNER TO FILL | Current code does not deduct India refunds | ACCEPT CURRENT BEHAVIOR or REQUIRE REVIEW, with private rationale | Private finance decision; `billing/revenue.py:month_report` | No setting; sandbox is already excluded, not an owner option to include it |
| D-SPEND: Spending authority | OWNER TO FILL | No spend inferred | HOLD or separately approved currency, cap, scope and date | Private budget decision | No setting |

## 1. Razorpay — IN

| Field | Private answer | Why needed | Exact format / example shape | Where found; public reference | Config destination |
|---|---|---|---|---|---|
| R-ENTITY: Merchant activation and entity attestation | OWNER TO FILL | Owner must pass applicable KYC | Private completion status, date and non-personal reference only | Owner activation workflow; [RKYC](https://razorpay.com/docs/payments/business-types-kyc-documents) | No KYC setting; do not store entity documents in repository |
| R-VERSION: Approved merchant record version | OWNER TO FILL | Startup requires an approved entity reference | Non-empty version string, such as OWNER-RECORD-VERSION (shape only) | Private approved finance record; not a Razorpay dashboard value | `MERCHANT_ENTITY_CONFIG_VERSION` |
| R-ID: Test key identifier | OWNER TO FILL | Authenticate test server calls | Opaque dashboard-issued string; secure form only; no prefix sample | Test mode → Account & Settings → Website and app settings → API Keys; [RKEY](https://razorpay.com/docs/payments/dashboard/account-settings/api-keys) | `RAZORPAY_KEY_ID` |
| R-SECRET: Test key secret | OWNER TO FILL | Authenticate test server calls | Opaque dashboard-issued string; secure form only; no prefix sample | Test mode → Account & Settings → Website and app settings → API Keys; [RKEY](https://razorpay.com/docs/payments/dashboard/account-settings/api-keys) | `RAZORPAY_KEY_SECRET` |
| R-HOOK: Webhook signing secret | OWNER TO FILL | Authenticate incoming payment events | Non-empty opaque string; secure form only | Account & Settings → Webhooks; [RHOOK](https://razorpay.com/docs/payments/dashboard/account-settings/webhooks) | `RAZORPAY_WEBHOOK_SECRET` → `RAZORPAY_WEBHOOK_SECRETS`; optional rotation: `RAZORPAY_PREVIOUS_WEBHOOK_SECRET` |
| R-URL: Webhook origin confirmation | OWNER TO FILL | Avoid registering an unverified host | HTTPS owner-confirmed origin + `/api/v1/webhooks/razorpay` | Webhook settings; [RHOOK](https://razorpay.com/docs/payments/dashboard/account-settings/webhooks); local handler route is repository-derived | `PUBLIC_BASE_URL` for canonical origin; endpoint path is code, no webhook URL env setting |
| R-GST: Accountant-approved GST invoice and credit-note policy | OWNER TO FILL | Version reference alone cannot issue compliant live documents | Private policy version, applicability, numbering and per-offer inclusive tax facts | Private accountant decision; `billing/finance.py`, `billing/numbering.py` | `MERCHANT_FINANCE_POLICY` (see legal fields); distinct from `MERCHANT_ENTITY_CONFIG_VERSION` |

## 2. Paddle — US and GB only

| Field | Private answer | Why needed | Exact format / example shape | Where found; public reference | Config destination |
|---|---|---|---|---|---|
| P-VERIFY: Seller, identity, domain and product review status | OWNER TO FILL | Owner must complete provider checks | Private status and date; no documents in Git | Account setup/domain review; [PBIZ](https://www.paddle.com/help/start/account-verification/what-is-business-verification) [PDOMAIN](https://www.paddle.com/help/start/account-verification/what-is-domain-verification) | No seller-verification config setting |
| P-pass-us-month: pass-us-month price identifier | OWNER TO FILL | Maps each existing subscription offer to a provider price | String: pri prefix, underscore, 26 lowercase letters/digits; no usable ID supplied | Catalog → product → price; [PPRICE](https://developer.paddle.com/build/products/create-products-prices/); exact UI position not verified (U01) | `PADDLE_PRICE_IDS["pass-us-month"]` |
| P-pass-us-year: pass-us-year price identifier | OWNER TO FILL | Maps each existing subscription offer to a provider price | String: pri prefix, underscore, 26 lowercase letters/digits; no usable ID supplied | Catalog → product → price; [PPRICE](https://developer.paddle.com/build/products/create-products-prices/); exact UI position not verified (U01) | `PADDLE_PRICE_IDS["pass-us-year"]` |
| P-pass-gb-month: pass-gb-month price identifier | OWNER TO FILL | Maps each existing subscription offer to a provider price | String: pri prefix, underscore, 26 lowercase letters/digits; no usable ID supplied | Catalog → product → price; [PPRICE](https://developer.paddle.com/build/products/create-products-prices/); exact UI position not verified (U01) | `PADDLE_PRICE_IDS["pass-gb-month"]` |
| P-pass-gb-year: pass-gb-year price identifier | OWNER TO FILL | Maps each existing subscription offer to a provider price | String: pri prefix, underscore, 26 lowercase letters/digits; no usable ID supplied | Catalog → product → price; [PPRICE](https://developer.paddle.com/build/products/create-products-prices/); exact UI position not verified (U01) | `PADDLE_PRICE_IDS["pass-gb-year"]` |
| P-API: Sandbox API key | OWNER TO FILL | Authenticate backend, checkout or webhook as appropriate | Opaque provider-issued string; secure form only; environment must match | My account → Settings → Authentication → API keys; [PAUTH](https://developer.paddle.com/api-reference/about/authentication/) | `PADDLE_API_KEY` |
| P-CLIENT: Sandbox client-side token | OWNER TO FILL | Authenticate backend, checkout or webhook as appropriate | Opaque provider-issued string; secure form only; environment must match | My account → Settings → Authentication; [PLIVE](https://developer.paddle.com/build/go-live-checklist/) | `PADDLE_CLIENT_TOKEN` |
| P-HOOK: Sandbox notification endpoint secret | OWNER TO FILL | Authenticate backend, checkout or webhook as appropriate | Opaque provider-issued string; secure form only; environment must match | Events → Notifications → destination; [PLIVE](https://developer.paddle.com/build/go-live-checklist/) [PHOOK](https://developer.paddle.com/webhooks/about/notification-destinations/) | `PADDLE_WEBHOOK_SECRET` → `PADDLE_WEBHOOK_SECRETS`; optional `PADDLE_PREVIOUS_WEBHOOK_SECRET` |
| P-URL: Notification URL confirmation | OWNER TO FILL | Deliver events to Maison | HTTPS owner-confirmed origin + `/api/v1/webhooks/paddle` | Events → Notifications; [PLIVE](https://developer.paddle.com/build/go-live-checklist/) | `PUBLIC_BASE_URL` for origin; route in code |
| P-TERMS: Product, recurrence, refund and merchant-of-record terms review | OWNER TO FILL | Existing code sells subscriptions, not a prepaid 30-day product | HOLD until owner resolves mismatch; dated private policy decision | Owner review; [PDOMAIN](https://www.paddle.com/help/start/account-verification/what-is-domain-verification); current implementation `billing/market_pass.py` | No terms-acceptance setting; do not accept terms through this worksheet |

## 3. Xendit — SG, PH, TH

| Field | Private answer | Why needed | Exact format / example shape | Where found; public reference | Config destination |
|---|---|---|---|---|---|
| X-SG-VERIFY: SG merchant and channel eligibility | OWNER TO FILL | Customer market is not necessarily country of incorporation | Private verified status, entity eligibility and enabled channel list | Owner account verification and Payment Channels; [XVERIFY](https://docs.xendit.co/docs/verifying-your-account) [XSETUP](https://docs.xendit.co/docs/payments-integration-setup); country-specific availability not verified (U02) | No eligibility config setting; not an authorization to add a paid market |
| X-SG-PRICE: SG 30-day inclusive Pass price | OWNER TO FILL | No price default exists | Positive integer minor units, not decimal/string/bool | Private pricing decision, not a dashboard price object | `XENDIT_PASS_PRICES["pass-sg-30d"]` |
| X-SG-STATUS: SG tax registration status | OWNER TO FILL | Accountant must determine lawful charging and document rules | REGISTERED / NOT REGISTERED / UNRESOLVED; private evidence | Accountant/tax authority, not provider dashboard | No explicit registration-status config; never invent a registration to satisfy validation |
| X-SG-RATE: SG inclusive tax rate | OWNER TO FILL | Computes net and tax from inclusive total | Integer basis points 0–5000; 100 basis points = 1 percent; no rate selected | Accountant decision; tax authority links in blocker note | `XENDIT_TAX["SG"].rate_bps` |
| X-SG-REG: SG registration number | OWNER TO FILL | Current validator requires non-empty registration | Non-empty string, exact authority-issued number; private form only | Accountant/registration record; not provider-issued | `XENDIT_TAX["SG"].registration` |
| X-PH-VERIFY: PH merchant and channel eligibility | OWNER TO FILL | Customer market is not necessarily country of incorporation | Private verified status, entity eligibility and enabled channel list | Owner account verification and Payment Channels; [XVERIFY](https://docs.xendit.co/docs/verifying-your-account) [XSETUP](https://docs.xendit.co/docs/payments-integration-setup); country-specific availability not verified (U02) | No eligibility config setting; not an authorization to add a paid market |
| X-PH-PRICE: PH 30-day inclusive Pass price | OWNER TO FILL | No price default exists | Positive integer minor units, not decimal/string/bool | Private pricing decision, not a dashboard price object | `XENDIT_PASS_PRICES["pass-ph-30d"]` |
| X-PH-STATUS: PH tax registration status | OWNER TO FILL | Accountant must determine lawful charging and document rules | REGISTERED / NOT REGISTERED / UNRESOLVED; private evidence | Accountant/tax authority, not provider dashboard | No explicit registration-status config; never invent a registration to satisfy validation |
| X-PH-RATE: PH inclusive tax rate | OWNER TO FILL | Computes net and tax from inclusive total | Integer basis points 0–5000; 100 basis points = 1 percent; no rate selected | Accountant decision; tax authority links in blocker note | `XENDIT_TAX["PH"].rate_bps` |
| X-PH-REG: PH registration number | OWNER TO FILL | Current validator requires non-empty registration | Non-empty string, exact authority-issued number; private form only | Accountant/registration record; not provider-issued | `XENDIT_TAX["PH"].registration` |
| X-TH-VERIFY: TH merchant and channel eligibility | OWNER TO FILL | Customer market is not necessarily country of incorporation | Private verified status, entity eligibility and enabled channel list | Owner account verification and Payment Channels; [XVERIFY](https://docs.xendit.co/docs/verifying-your-account) [XSETUP](https://docs.xendit.co/docs/payments-integration-setup); country-specific availability not verified (U02) | No eligibility config setting; not an authorization to add a paid market |
| X-TH-PRICE: TH 30-day inclusive Pass price | OWNER TO FILL | No price default exists | Positive integer minor units, not decimal/string/bool | Private pricing decision, not a dashboard price object | `XENDIT_PASS_PRICES["pass-th-30d"]` |
| X-TH-STATUS: TH tax registration status | OWNER TO FILL | Accountant must determine lawful charging and document rules | REGISTERED / NOT REGISTERED / UNRESOLVED; private evidence | Accountant/tax authority, not provider dashboard | No explicit registration-status config; never invent a registration to satisfy validation |
| X-TH-RATE: TH inclusive tax rate | OWNER TO FILL | Computes net and tax from inclusive total | Integer basis points 0–5000; 100 basis points = 1 percent; no rate selected | Accountant decision; tax authority links in blocker note | `XENDIT_TAX["TH"].rate_bps` |
| X-TH-REG: TH registration number | OWNER TO FILL | Current validator requires non-empty registration | Non-empty string, exact authority-issued number; private form only | Accountant/registration record; not provider-issued | `XENDIT_TAX["TH"].registration` |
| X-SECRET: Test secret key | OWNER TO FILL | Server authentication; public key only supports card tokenization in provider docs | Opaque dashboard string; secure form only; public key is optional in Maison validator | Settings → Developers → API Keys; [XSETUP](https://docs.xendit.co/docs/payments-integration-setup) [XKEY](https://docs.xendit.co/docs/api-keys) | `XENDIT_SECRET_KEY` |
| X-PUBLIC: Test public key, only if needed | OWNER TO FILL | Server authentication; public key only supports card tokenization in provider docs | Opaque dashboard string; secure form only; public key is optional in Maison validator | Settings → Developers → API Keys; [XSETUP](https://docs.xendit.co/docs/payments-integration-setup) [XKEY](https://docs.xendit.co/docs/api-keys) | `XENDIT_PUBLIC_KEY` |
| X-CALLBACK: Invoice callback verification token | OWNER TO FILL | Authenticates incoming callback | Opaque string, minimum 8 characters in validator; secure form only | Settings → Webhooks; [XHOOK](https://docs.xendit.co/docs/handling-webhooks/) | `XENDIT_CALLBACK_TOKEN` → `XENDIT_CALLBACK_TOKENS`; optional `XENDIT_PREVIOUS_CALLBACK_TOKEN` |
| X-URL: Invoice callback URL confirmation | OWNER TO FILL | Receive paid/expired notifications | HTTPS owner-confirmed origin + `/api/v1/webhooks/xendit` | Settings → Webhooks; [XSETUP](https://docs.xendit.co/docs/payments-integration-setup); legacy invoice topic [XINVOICE](https://docs.xendit.co/apidocs/set-webhook-url) | `PUBLIC_BASE_URL` for origin; route in code |

### Exact Xendit JSON structure (non-executable placeholders)

The unquoted integer placeholders below deliberately make these templates invalid JSON until the owner supplies integers privately. Do not replace them with quoted strings or guessed numbers. The inclusive mode is a code invariant, not an owner-selected tax rate.

```text
{
  "pass-sg-30d": <OWNER TO FILL: positive integer SGD minor units>,
  "pass-ph-30d": <OWNER TO FILL: positive integer PHP minor units>,
  "pass-th-30d": <OWNER TO FILL: positive integer THB minor units>
}
```

Feeds `XENDIT_PASS_PRICES`.

```text
{
  "SG": {"mode": "inclusive", "rate_bps": <OWNER TO FILL: integer>, "registration": "OWNER TO FILL"},
  "PH": {"mode": "inclusive", "rate_bps": <OWNER TO FILL: integer>, "registration": "OWNER TO FILL"},
  "TH": {"mode": "inclusive", "rate_bps": <OWNER TO FILL: integer>, "registration": "OWNER TO FILL"}
}
```

Feeds `XENDIT_TAX`. Sources: `billing/xendit_pass.py:_spec`, `billing/xendit.py:tax_config/tax_figures`, `config/payments.py:validate_xendit`, `billing/markets.py`. Minor units are integers with two-decimal currency exponents for these markets. Tax registration is required even for a zero rate; code does not establish whether the entity is lawfully registered. A non-registered case requires accountant and integration review, never a dummy registration. Tax-exclusive mode is unsupported. `tax_config` returns mode/rate only; it checks registration but does not return it for the frozen tax snapshot.

## 4. Legal and finance

| Field | Private answer | Why needed | Exact format / example shape | Where found; public reference | Config destination |
|---|---|---|---|---|---|
| L-POLICIES: Terms, refund and privacy policy URLs and versions | OWNER TO FILL | Public disclosures must match actual product | HTTPS URL plus version/date per policy and market | Private owner/accountant record; source behavior as named | No payment env setting; publish only through separately authorized integration |
| L-ADULT: Adults-only attestation | OWNER TO FILL | Scope is adults 18+ and no child data collection | Private dated confirmation or unresolved issue | Private owner/accountant record; source behavior as named | `MAISON_ACCOUNT_MODES` is code-derived; no change requested |
| L-IDENTITY: Legal name, correspondence address, issuer country and tax identity | OWNER TO FILL | Invoice issuer must match seller | Exact official strings; two-letter country code from the actual issuer record; all held privately | Private owner/accountant record; source behavior as named | `MERCHANT_FINANCE_POLICY.issuer` with `legal_name`, `address`, `country`, accountant-reviewed `tax_id` where applicable |
| L-VERSION: Approved finance policy version and approval evidence | OWNER TO FILL | Immutable financial snapshots need an approved policy | Non-empty version; private approval evidence; no approval prefilled | Private owner/accountant record; source behavior as named | `MERCHANT_FINANCE_POLICY.version` and `.approved`; not the entity version setting |
| L-NUMBER: Invoice and credit-note numbering policy | OWNER TO FILL | Unique lawful visible series | `scheme`: fy_sequence or reviewed prefix_uuid; `prefix` and `credit_note_prefix`: 1–12 uppercase letters/digits/hyphens; private approved choices | Private owner/accountant record; source behavior as named | `MERCHANT_FINANCE_POLICY.numbering`; `billing/numbering.py:parameters` |
| L-SEQUENCE: Fiscal sequence parameters or non-GST applicability | OWNER TO FILL | Determines serial, fiscal year and allowed scheme | fy_sequence: integer start month 1–12, width 1–10, IANA time_zone, version; prefix+4 fiscal digits+width ≤16. prefix_uuid: applicability reviewed_non_gst and non-empty evidence_ref | Private owner/accountant record; source behavior as named | `MERCHANT_FINANCE_POLICY.numbering` keys `fiscal_year_start_month`, `width`, `time_zone`, `version`, or `applicability`, `evidence_ref` |
| L-OFFER-TAX: Exact per-offer tax and evidence | OWNER TO FILL | Live India finance cannot infer tax from a registration string | Key exact offer UUID; integer offer_version, price_minor, tax_minor within total; territory, currency, basis inclusive, non-empty evidence_ref and label; optional components sum to tax_minor | Private owner/accountant record; source behavior as named | `MERCHANT_FINANCE_POLICY.offer_tax`; see `billing/finance.py:live_snapshot` |
| L-REFUND: Refund approver and dispute responsibility | OWNER TO FILL | An authorized person must handle requests | Private staff identity, backup role, permission and response policy; no personal data here | Private owner/accountant record; source behavior as named | Staff permission `billing.approve_refund`; no approver env setting |
| L-QUALIFIER: Sandbox buyer and approver readiness | OWNER TO FILL | Attended runs need verified staff and residence alignment | Private identifiers only; exactly one qualifier; buyer active/verified/staff; approver active/verified/staff with refund permission | Private owner/accountant record; source behavior as named | `MAISON_SANDBOX_QUALIFIERS`; command `--buyer` / `--approver`; never paste identities in committed commands |
| L-XPOLICY: SG/PH/TH invoice and credit-note decisions | OWNER TO FILL | Live Xendit remains blocked pending implementation | One signed policy per market; see accountant questions | Private owner/accountant record; source behavior as named | No existing Xendit live receipt-policy setting; `XENDIT_TAX` alone is insufficient |

Credential rows describe test/sandbox handoff. For a later separately authorized release, the owner must supply separate environment-specific credentials through the secure form, never reuse a test value as live or enter any actual value in this worksheet. The same named config destinations are environment-scoped; this is not an instruction to activate a live environment. [Razorpay keys](https://razorpay.com/docs/payments/dashboard/account-settings/api-keys), [Paddle environment separation](https://developer.paddle.com/build/go-live-checklist/), [Xendit keys](https://docs.xendit.co/docs/api-keys).

## 5. Sign-off, held

Private review decision: OWNER TO FILL (HOLD / RETURN FOR CORRECTION / ACCEPT PREPARATION ONLY).
Private owner signature and date: OWNER TO FILL.

Accepting this documentation is not live approval. Use [switch-on log](SWITCH_ON_LOG_TEMPLATE.md) only in a separately authorized release. Do not enter secrets or personal signatures in Git.
