# Payments go-live: owner checklist (4 December 2026)

Scope: six active territories. India via Razorpay (INR), US and UK via Paddle (merchant of record, USD/GBP), Singapore, Philippines and Thailand via Xendit (Maison is the seller; SGD/PHP/THB). Adults 18+ only. Everything below is owner-only: an account, an approval, a price, a legal fact or a spending decision. Claude does the configuration, sandbox runs and deploys once each item is supplied. Nothing here is live today: every provider is switched off, webhooks answer 503 and checkout is disabled while free access is on.

Rule of the sequence: **sandbox first, one market at a time, free access ends last.** Never paste a key into chat; Claude asks for each through the secure credential form.

## 0. Decisions only you can make

- [ ] **Prices** per market, tax-inclusive, in minor-unit-safe amounts: IN (planned INR 99 / month reference), US USD, GB GBP, SG SGD, PH PHP, TH THB. No default exists for the Xendit markets; an offer cannot be created without your number.
- [ ] **Tax facts** per Xendit market: your registration number and rate (SG GST, PH VAT, TH VAT) and whether you are registered. The system accepts tax-inclusive pricing only and fails closed without this.
- [ ] **Which markets open first.** `MAISON_PAID_MARKETS` currently `IN,US,GB`; SG/PH/TH stay off until you say so.
- [ ] **When free access ends** (the single switch, `MAISON_FREE_ACCESS`). Ending it makes the Pass a paid product everywhere that is open.
- [ ] **Finance decision on refunded India Pass revenue** (`billing/revenue.py`): how refunded sandbox/pre-release amounts are treated in reporting.
- [ ] **Spending authority** for any paid plan the providers or an accountant require (new spend needs the applicable budget authority).

## 1. Razorpay (India)

- [x] Test key, key secret and webhook configured on Render (27 Nov 2026).
- [ ] Complete **merchant KYC / activation** for live payments; supply the legal entity details.
- [ ] Give Claude the **MERCHANT_ENTITY_CONFIG_VERSION** (the approved merchant/entity record the invoices must carry).
- [ ] Confirm the **GST invoice policy** with your accountant (invoice numbering and credit notes exist; the rules are yours).
- [ ] Sandbox: Claude runs `qualify_razorpay_sandbox`; you make one test payment when it prints the checkout path.
- [ ] Live sign-off in writing, then Claude sets `RAZORPAY_MODE=live` and `RAZORPAY_LIVE_APPROVED=true`. Live webhook URL: `/api/v1/webhooks/razorpay` with `payment.captured` and `order.paid`.
- [ ] Sellable India offers: with Razorpay live, `founding_pass create` makes new non-test versions (₹99 / ₹999), then `founding_pass approve-merchant` and `founding_pass activate`. The 8-narrated-title start condition was dropped by the owner on 11 Dec 2026.

## 2. Paddle (US and UK only)

- [ ] Create the **Paddle account** and pass Paddle's seller verification (website, product and refund policy review). Paddle must approve the product before live.
- [ ] Create one **price per market** (USD, GBP) and give Claude the price IDs (`PADDLE_PRICE_IDS`).
- [ ] Create the **API key**, **client-side token** and **notification (webhook) secret** in sandbox first, then live. Webhook URL: `/api/v1/webhooks/paddle`.
- [ ] Confirm Paddle's **terms, refund window and tax handling** match the Pass copy (Paddle is merchant of record and issues the tax invoice).
- [ ] Sandbox: Claude runs `qualify_paddle_sandbox`; you make one test payment.
- [ ] Live sign-off in writing, then Claude sets `PADDLE_ENV=live` and `PADDLE_LIVE_APPROVED=true`.

## 3. Xendit (SG, PH, TH)

- [ ] Open the **Xendit business account** and complete verification for each market you will sell in (SG, PH, TH are separate onboarding checks); confirm the payment methods you want hosted checkout to offer.
- [ ] Create **test secret and public keys**, and an **invoice callback token**. Register the callback URL `/api/v1/webhooks/xendit` for invoice paid/expired events in the dashboard.
- [ ] Supply the **prices** (`XENDIT_PASS_PRICES`) and **tax entries** (`XENDIT_TAX`) from section 0. Nothing defaults.
- [ ] Sandbox: Claude runs `qualify_xendit_sandbox --market SG|PH|TH`. This also settles the field names still marked `VERIFY` in `billing/xendit_fields.py`; a mismatch is fixed from the evidence before any live step.
- [ ] **Live is not yet possible by configuration alone.** The code refuses live Xendit checkout until a per-market tax invoice/receipt policy exists, because Maison is the seller and a fake receipt is not acceptable. You need to supply the invoice rules (SG GST invoice, PH VAT receipt, TH tax invoice wording and numbering) with an accountant; Claude then builds and qualifies it. Treat this as the longest item.
- [ ] Live keys and `XENDIT_LIVE_APPROVED=true` only after that, with written sign-off.

## 4. Legal and compliance, all providers

- [ ] **Terms, refund policy and privacy notice** reviewed for each active region, including the 30-day prepaid Pass with no automatic renewal.
- [ ] **Adults-only** statement stays accurate (no child data collected).
- [ ] **Business identity** on invoices and the checkout pages (legal name, address, tax numbers) matches each merchant account.
- [ ] A named person to handle **refund approvals** (a staff account with the refund permission) and disputes.

## 5. Switch-on order (Claude executes, you approve each step)

1. Sandbox qualification evidence for the market passes (`needs_owner` means a step still waits on you).
2. Live credentials saved through the secure form; live approval flag set; deploy.
3. One real small purchase by you in the market, then a real refund, checking invoice, entitlement and revocation.
4. Open that market in `MAISON_PAID_MARKETS`.
5. When every market you want is verified: end free access (`MAISON_FREE_ACCESS=false`).
6. Watch the first day: webhook receipts, reconcile jobs, refund jobs, failed payments.

**Rollback:** set `MAISON_FREE_ACCESS=true` again (blocks new orders before any merchant call) and disable the provider flag; historical records, invoices and refunds stay intact.

## Not covered by this checklist

Real-device acceptance, store exports, title publication rights and the five unpublished December English packets are separate release gates. Local and sandbox success does not certify a live merchant, rights or production readiness.
