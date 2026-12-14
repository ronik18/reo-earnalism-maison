# Razorpay and Paddle: manual setup steps for Earnalism production (7 December 2026)

Who does what: **you** do everything in a provider dashboard and everything legal or financial. **Claude** sets Render configuration, runs the sandbox qualification, deploys and checks. Nothing here is live today: both providers are off in production (`RAZORPAY_MODE` defaults to test, `RAZORPAY_ENABLED` and the approval flag are unset, the key id is a test key; Paddle is disabled). `MAISON_FREE_ACCESS` is already `false`.

Rules throughout:
- **Never paste a key, secret, token or password into chat, a file, a PR or a screenshot.** Give each to Claude through the secure credential form, or set it yourself in Render → the service → Environment.
- **Sandbox first, then live.** Never reuse a test value as live; the app refuses a test key in live mode.
- One market at a time. India (Razorpay) and US/GB (Paddle) are independent; you can do either first.
- Dashboard click paths change. Where a path below is marked *(verify)*, use the provider's search or current docs; the values and order matter, not the menu names.

---

## Part 1. Razorpay (India, INR)

Product: the founding Earnalism Pass, prepaid and one-off per purchase, no automatic renewal. Fixed in code at INR 99 for 30 days (`founding-pass-month`, 9900 paise) and INR 999 for a year (`founding-pass-year`, 99900 paise). Changing a price is a code change, not a setting.

### 1.1 Account and activation (owner only)
1. Sign in to the Razorpay dashboard for the business that will sell the Pass (the legal entity, not a personal account).
2. Complete **account activation / KYC** for live payments: business type and registration, PAN, GSTIN if registered, authorised signatory, registered address, website `https://theearnalism.com`, and a settlement bank account. Provide only what Razorpay asks for. Do not send these documents to Claude.
3. Provide Razorpay the product and policy pages it reviews: website, terms, refund policy, privacy notice, contact details. These must match what the site shows. (Claude can help produce the exact page URLs.)
4. Wait for activation. You can proceed with sandbox work while review is pending.

### 1.2 Live API keys
1. Switch the dashboard to **Live mode** once activated.
2. Account & Settings → Website and app settings → **API Keys** → Generate Key *(verify)*.
3. The Key Secret is shown **once**. Do not copy it into chat. Either enter it straight into the Render environment or into Claude's secure credential form.
4. Record only: the Key Id begins with the live prefix. Claude checks that.

### 1.3 Live webhook
1. Account & Settings → **Webhooks** → Add new webhook (live mode) *(verify)*.
2. URL: `https://theearnalism.com/api/v1/webhooks/razorpay`
3. Choose your own webhook secret (long, random). Subscribe to events `payment.captured` and `order.paid`.
4. Give the secret to Claude through the secure form. Keep a private copy in your password manager.

### 1.4 Finance policy (owner and accountant)
Live invoices are refused without an approved finance policy. You and your accountant decide, and Claude only assembles the JSON:
- Merchant record version string you define (becomes `MERCHANT_ENTITY_CONFIG_VERSION`).
- Issuer legal name, registered address, country `IN`.
- Invoice numbering scheme (`prefix_uuid` or `fy_sequence`) and an uppercase prefix.
- Per offer (month, year): the tax amount contained in the price, in paise, the tax label (for example GST), and a reference to the accountant's note.
- Whether credit notes follow the same numbering.
- Your decision on how refunded India Pass revenue is treated in reporting.

Then say in writing: "policy approved". Claude sets `approved: true` only after that.

### 1.5 Sandbox qualification (Claude runs, you pay once)
1. With Razorpay **test** keys and a **test** webhook already set, Claude runs `qualify_razorpay_sandbox`. It prints a checkout path.
2. You complete one test payment with Razorpay's test card or UPI details.
3. Claude writes the evidence file and confirms invoice, entitlement and refund behaviour in sandbox.

### 1.6 Go live (each step needs your yes)
1. You confirm: live keys saved, live webhook registered, policy approved, terms reviewed.
2. Claude sets on Render: live key id and secret, live webhook secret, `MERCHANT_ENTITY_CONFIG_VERSION`, `MERCHANT_FINANCE_POLICY`, `RAZORPAY_MODE=live`, `RAZORPAY_ENABLED=true`, and, only after your written sign-off, `RAZORPAY_LIVE_APPROVED=true`. Claude deploys.
3. You make **one real small purchase** as a member in India. Claude checks: webhook received, order paid, entitlement granted, invoice carries your issuer and tax details.
4. You request a **real refund** through the product and a staff user with refund permission approves it. Claude checks the refund, the entitlement revocation and the credit note.
5. Claude confirms `IN` in `MAISON_PAID_MARKETS` (currently `IN,US,GB`).
6. Watch the first day: webhook receipts, reconcile and refund jobs, failed payments.

Rollback: disable the provider flag (`RAZORPAY_ENABLED=false`); new orders stop, records and refunds stay.

---

## Part 2. Paddle (United States and United Kingdom only)

**Read this first.** The Paddle product in code is a **recurring subscription**, not a prepaid no-renewal Pass:
- US: USD 3.99 monthly (`pass-us-month`) and USD 39.00 yearly (`pass-us-year`).
- GB: GBP 3.49 monthly (`pass-gb-month`) and GBP 34.00 yearly (`pass-gb-year`).
- Four Paddle prices are required, one per code. Cancellation is at period end.
The "30-day prepaid, no automatic renewal" wording used for India does **not** describe Paddle. Decide before you onboard: either accept the subscription product and make the site, terms and Paddle product description say so, or ask for a code change to a one-off product. This is an owner decision; do not proceed to live until it is made.

Paddle is the **merchant of record** for US and GB: it sells to the customer, collects and remits tax, and issues the tax invoice.

### 2.1 Account and verification (owner only)
1. Create a Paddle account (live) for the legal entity. Paddle also has a separate **Sandbox** account at its own sandbox dashboard; create that too for testing.
2. Complete **business verification** and **domain verification** for `theearnalism.com`. Paddle reviews the website, product, pricing and refund policy before approving live selling. Have ready: business registration, authorised person identification, address, bank details for payouts, and the website pages (terms, privacy, refund policy). Provide only what Paddle requests.
3. Make sure the site's terms and refund policy state Paddle as the seller of record for US/GB sales, as Paddle requires. Paddle must approve the product before live.

### 2.2 Products and prices (sandbox first, then live)
Do this twice: once in Sandbox, once in Live. Price ids differ per environment.
1. Catalog → Products → create one product, "Earnalism Pass" *(verify path)*.
2. Add **four recurring prices** on it, tax-inclusive where Paddle offers the choice for the market:
   - USD 3.99 every 1 month
   - USD 39.00 every 1 year
   - GBP 3.49 every 1 month
   - GBP 34.00 every 1 year
3. Copy each price's id (starts with `pri_`). Price ids are identifiers, not secrets, but keep them private to avoid confusion. Give them to Claude in this shape:
   - `pass-us-month` → `pri_…`
   - `pass-us-year` → `pri_…`
   - `pass-gb-month` → `pri_…`
   - `pass-gb-year` → `pri_…`
   (These become `PADDLE_PRICE_IDS`.)

### 2.3 Credentials
For each environment (sandbox, then live):
1. Developer tools → **Authentication** *(verify)*.
2. Create an **API key** (sandbox keys begin `pdl_sdbx_`, live keys `pdl_live_`). Give it to Claude through the secure form only.
3. Create a **client-side token** (sandbox `test_…`, live `live_…`). Secure form only.
4. Developer tools → **Notifications** → new destination *(verify)*:
   - URL: `https://theearnalism.com/api/v1/webhooks/paddle`
   - Subscribe to the subscription and transaction events Maison uses. Claude lists the exact event names from `billing/` before you tick them.
   - Copy the destination's **secret key**. Secure form only.

### 2.4 Sandbox qualification (Claude runs, you pay once per market)
1. With sandbox credentials and sandbox price ids set, Claude runs `qualify_paddle_sandbox --market US` then `--market GB` (monthly or yearly with `--unit`).
2. You make one sandbox purchase per market with Paddle's test card. Claude records evidence, including period-end cancellation.
3. Note: renewal is not observed in the sandbox command, so a pass does not prove live renewal behaviour.

### 2.5 Go live (each step needs your yes)
1. You confirm: Paddle approved your account, domain and product; live prices created; live keys and live webhook created; the subscription-vs-prepaid decision made; site terms updated.
2. Claude sets on Render: live API key, client token, webhook secret, `PADDLE_PRICE_IDS` (live ids), `PADDLE_ENV=live`, `PADDLE_ENABLED=true`, and, only after your written sign-off, `PADDLE_LIVE_APPROVED=true`. The code refuses live without that flag. Claude deploys.
3. You make **one real small purchase** in each market you open (US, GB), cancel at period end, and request one real refund. Claude checks the webhook, entitlement, Paddle's tax invoice and the revocation.
4. Keep `MAISON_PAID_MARKETS` to the markets you verified. Add `US` or `GB` only after that market passes step 3.
5. Watch the first day: webhook deliveries in Paddle's notification log, reconcile jobs, refunds, failed payments.

Rollback: set `PADDLE_ENABLED=false`; new checkouts stop. Existing subscriptions keep running at Paddle until cancelled there or by the member, so cancel any test subscriptions in the dashboard.

---

## Part 3. Common to both

- **Terms, refund policy, privacy notice** reviewed for each market. Adults 18+ only; no child data collected.
- **Business identity** on invoices and checkout pages matches each merchant account.
- **A named staff account** with refund permission, and a process for disputes and chargebacks.
- **Spending:** any paid plan a provider or accountant requires needs the applicable budget authority first.
- **What Claude never does:** open accounts, complete KYC, accept terms, enter or read secrets, or set a live-approval flag without your written yes.

## Checklist to hand back to Claude

- [ ] Razorpay activated; live key id and secret supplied (secure form); live webhook registered and secret supplied.
- [ ] Finance policy decided and "policy approved" stated.
- [ ] Razorpay sandbox test payment made; real purchase and real refund done after go-live.
- [ ] Paddle subscription-vs-prepaid decision made; Paddle account, domain and product approved.
- [ ] Four live Paddle price ids, API key, client token, webhook secret supplied.
- [ ] Paddle sandbox purchase per market; real purchase, cancellation and refund after go-live.
- [ ] Written live sign-off for each provider.
