# Razorpay live worksheet for Codex browser control (5 December 2026)

Purpose: Codex, driving a browser the owner has already signed in to, gathers every **non-secret** fact Maison needs to take Razorpay (India, INR) live and records it here. Claude then configures, qualifies and deploys. This worksheet changes nothing at Razorpay and nothing in production.

Scope: India only. Razorpay is the India provider (Paddle US/GB, Xendit SG/PH/TH are separate). Adults 18+. Live gating is in `config/settings.py` (a `rzp_live_` key, secret, webhook secret, `MERCHANT_ENTITY_CONFIG_VERSION`, `RAZORPAY_LIVE_APPROVED`) and `billing/finance.py` `live_snapshot` (approved `MERCHANT_FINANCE_POLICY`).

## Hard rules for Codex

1. **Read only.** Do not click Submit, Activate, Accept, Generate Key, Regenerate, Create Webhook, Enable, Pay, Refund or any button that changes account state. Navigate, read, screenshot nothing that contains a secret.
2. **Never reveal, copy, type or store a secret.** Key Secret, webhook secret, API keys, passwords, OTPs, bank, PAN, Aadhaar, director IDs: do not read them aloud, write them into this file, a commit, a PR, a log or chat. If a page shows one, stop at that step, write `OWNER ACTION (secret)` in the row, and move on. Secrets go to Claude only through the secure credential form.
3. **Do not accept terms, complete KYC, or submit any form for the owner.** Record status (for example "KYC: activated / pending / needs info") only.
4. **Only `OWNER TO FILL` rows may be edited.** Keep every placeholder you cannot confirm as `OWNER TO FILL`. Never guess a GSTIN, legal name, address, price, tax figure or version. A guessed value is worse than an empty one.
5. Territory is exactly IN. Do not touch other providers. Do not set any `*_LIVE_APPROVED`, `RAZORPAY_MODE`, `RAZORPAY_ENABLED` or Render value.
6. No email addresses, phone numbers, account ids or personal details in this file. Use status words and dates.
7. If anything asks for a decision the owner must make, write it under "Owner decisions" and stop; do not choose.

## A. Facts Codex can read in the Razorpay dashboard (non-secret)

| Id | Item | Where (dashboard) | Record here | Value |
|---|---|---|---|---|
| A1 | Account activation status for live payments | Home / Account & Settings → activation banner | One of: `activated`, `pending review`, `needs info`, `not started`. Date seen | OWNER TO FILL |
| A2 | Live mode available (toggle exists, not blocked) | Mode switch at top of dashboard | `available` / `blocked` + reason shown | OWNER TO FILL |
| A3 | Settlement account verified | Settings → Bank accounts | `verified` / `pending` / `none` (no account numbers) | OWNER TO FILL |
| A4 | Business legal name as registered | Settings → Business | Exact text as shown | OWNER TO FILL |
| A5 | Registered address as shown | Settings → Business | Exact text as shown | OWNER TO FILL |
| A6 | GSTIN shown on the account | Settings → Business / Tax | GSTIN, or `not registered` | OWNER TO FILL |
| A7 | Payment methods enabled (UPI, cards, netbanking, wallets) | Settings → Payment methods | List, enabled only | OWNER TO FILL |
| A8 | Live webhook already registered? | Settings → Webhooks (live mode) | `none`, or the registered URL and the subscribed events only. Never the secret | OWNER TO FILL |
| A9 | Live API keys exist? | Settings → API keys (live) | `yes (generated <date>)` / `no`. Never the key id value, never the secret | OWNER TO FILL |
| A10 | Refund / settlement timeline shown for the account | Settings → Refunds / Settlements | Short text | OWNER TO FILL |

Webhook target the owner must register (Codex may only confirm it is absent or present): `https://theearnalism.com/api/v1/webhooks/razorpay`, events `payment.captured` and `order.paid`.

## B. Facts that come from the owner and their accountant (Codex only checks they exist in the owner's files, otherwise leaves them)

| Id | Item | Shape (no real values here) | Config it feeds | Value |
|---|---|---|---|---|
| B1 | Approved merchant record version | Non-empty string the owner defines, e.g. `OWNER-RECORD-VERSION` | `MERCHANT_ENTITY_CONFIG_VERSION` | OWNER TO FILL |
| B2 | Issuer legal name | Text, equals A4 unless the owner says otherwise | `MERCHANT_FINANCE_POLICY.issuer.legal_name` | OWNER TO FILL |
| B3 | Issuer address | Text, equals A5 unless the owner says otherwise | `...issuer.address` | OWNER TO FILL |
| B4 | Issuer country | `IN` | `...issuer.country` | OWNER TO FILL |
| B5 | Invoice numbering scheme | `prefix_uuid` or `fy_sequence` (accountant chooses) | `...numbering.scheme` | OWNER TO FILL |
| B6 | Invoice prefix | Uppercase letters, digits, hyphen, 1 to 40 chars | `...numbering.prefix` | OWNER TO FILL |
| B7 | India Pass price, tax-inclusive, in paise | Integer minor units | the production Pass offer price | OWNER TO FILL |
| B8 | Tax amount inside that price, in paise | Integer, between 0 and the price | `...offer_tax.<offer id>.tax_minor` | OWNER TO FILL |
| B9 | Tax label | Text such as `GST` | `...offer_tax.<offer id>.label` | OWNER TO FILL |
| B10 | Tax component breakdown (optional) | List of `{label, tax_minor, rate_bps}` that sums to B8 | `...offer_tax.<offer id>.components` | OWNER TO FILL |
| B11 | Evidence reference for the tax figure | Pointer to the accountant's note, no document contents | `...offer_tax.<offer id>.evidence_ref` | OWNER TO FILL |
| B12 | Policy approved by the owner | `true` only after the owner signs | `MERCHANT_FINANCE_POLICY.approved` | OWNER TO FILL |

`MERCHANT_FINANCE_POLICY` shape Claude will assemble (placeholders only, the offer id is filled by Claude from the production database):

```json
{
  "approved": false,
  "version": "OWNER TO FILL",
  "issuer": {"legal_name": "OWNER TO FILL", "address": "OWNER TO FILL", "country": "IN"},
  "numbering": {"scheme": "OWNER TO FILL", "prefix": "OWNER TO FILL"},
  "offer_tax": {
    "<production offer id>": {
      "offer_version": 0,
      "territory": "IN",
      "currency": "INR",
      "price_minor": 0,
      "basis": "inclusive",
      "tax_minor": 0,
      "label": "OWNER TO FILL",
      "evidence_ref": "OWNER TO FILL"
    }
  }
}
```

The code rejects the policy unless the price, currency, territory and offer version match the live offer exactly and `approved` is `true`.

## C. Owner decisions (Codex leaves blank and lists only if it saw a prompt for one)

| Id | Decision | Owner answer |
|---|---|---|
| C1 | Live price for the India Pass (reference plan: INR 99 per month) | OWNER TO FILL |
| C2 | Treatment of refunded sandbox or pre-release India Pass revenue in reporting (`billing/revenue.py`) | OWNER TO FILL |
| C3 | Named staff account that approves refunds and handles disputes | OWNER TO FILL |
| C4 | Terms, refund policy and privacy notice reviewed for India, including the 30-day prepaid Pass with no automatic renewal | OWNER TO FILL |
| C5 | Written live sign-off for Claude to set `RAZORPAY_LIVE_APPROVED=true` | OWNER TO FILL |

## D. Secrets the owner provides to Claude (not through Codex, not through this file)

| Item | Config | How |
|---|---|---|
| Live key id | `RAZORPAY_KEY_ID` | Secure credential form |
| Live key secret | `RAZORPAY_KEY_SECRET` | Secure credential form |
| Live webhook secret | `RAZORPAY_WEBHOOK_SECRET` | Secure credential form |

The key id must start with the live prefix for `RAZORPAY_MODE=live`; a test value cannot be reused as live.

## E. After this worksheet is complete (Claude, with owner approval of each step)

1. Save D and the assembled B policy on Render; set `RAZORPAY_MODE=live`, `RAZORPAY_ENABLED=true`; set `RAZORPAY_LIVE_APPROVED=true` only after C5.
2. Run `qualify_razorpay_sandbox` and keep the evidence file; owner makes one test payment.
3. Deploy; owner makes one real small purchase, then a real refund. Claude checks invoice, entitlement, webhook receipt and revocation.
4. Confirm `IN` in `MAISON_PAID_MARKETS`; watch the first day (webhooks, reconcile, refunds, failures).
5. Rollback: disable the provider flag (stops new orders); records, invoices and refunds stay.

## Codex report

When done, report: each A row status, which B/C rows are still `OWNER TO FILL`, any place a secret was on screen (without its value), and any dashboard prompt that needed an owner decision. State plainly that nothing was submitted, activated, accepted, generated or changed at Razorpay, and that no secret was read into the repository.
