# Paying accounts for India, the United States and the United Kingdom — design

Status: **draft for owner review** (28 Nov 2026). Replaces Task 15 of `docs/superpowers/plans/2026-11-25-earnalism-revenue-phases-5-9.md` (Phase 9) and carries Steps 3.4/3.5 of `plans/pending/earnalism-revenue-growth.md`. Implementation plan: `docs/superpowers/plans/2026-11-28-paying-accounts-in-us-gb.md`.

Scope is **build and sandbox proof only**. Free access (`MAISON_FREE_ACCESS=true`) stays on in production; real charging starts only on a later owner instruction, and every switch to live is configuration plus an audited command, never a code change. Nothing here authorizes spending, a live merchant activation or a change to the publication whitelist.

## 1. Decision log

### Owner decisions (28 Nov 2026, binding)

| # | Decision | Consequence |
|---|---|---|
| P1 | Do not wait for "10 paying Indian Pass members"; build India + US/UK paying accounts now. | The 27 Nov trigger amendment (Phase 9 spec) is withdrawn; this design is Phase 9. |
| P2 | US/UK pay through **Paddle as merchant of record** (Paddle Billing API, overlay checkout, webhooks). Paddle collects and remits UK VAT and US sales tax. **Owner-approved baseline deviation for US/GB only**; Razorpay stays the India provider. | A second payment provider joins the approved stack for two markets. No other stack change. `docs/APPROVED_BASELINE.md` records the amendment. |
| P3 | Prices: US **USD 3.99/month, USD 39/year**; UK **GBP 3.49/month, GBP 34/year**, shown VAT-inclusive. India keeps its founding plans (`billing/founding.py`: INR 99/month = `9900`, INR 999/year = `99900`). | Minor units: USD `399`/`3900`, GBP `349`/`3400`. Paddle computes and adds US sales tax at checkout. |
| P4 | Build + sandbox only. India: Razorpay test mode end to end (Step 3.5). US/UK: Paddle sandbox end to end. Free access stays on in production; live charging only by a later owner instruction, behind configuration. | Live flags default off and refuse startup when incomplete (section 7). |

### Claude's calls (owner may change any of them at review)

| # | Call | Why |
|---|---|---|
| C1 | **Market = the account's declared country of residence**, accepted only when the trusted edge country agrees at declaration and again at checkout; Paddle's billing-address country must also match at completion. Never from IP alone, never from the declaration alone. | Two independent signals; a traveller cannot buy in the wrong market, a VPN alone cannot pick one. |
| C2 | Each market has exactly one provider and currency: IN → Razorpay/INR, US → Paddle/USD, GB → Paddle/GBP, enforced by a database check on offers and orders. BR, SG, MY, ID, PH, TH have **no paid offer yet** and stay on free access. | "A market's offer is purchasable only from that market's provider." |
| C3 | **India Pass is sold as a prepaid month or year** through the existing, already-qualified Razorpay one-time order adapter (offer kind `one_time_pass`, platform-scope entitlement for the paid term), no auto-renewal. Razorpay recurring mandates stay unbuilt. | Step 3.5 asks for "the existing Razorpay adapter … hosted-offer sandbox journey". Recurring UPI/e-mandate is a much larger, separately qualified piece (open question O1). |
| C4 | US/GB Pass is an **auto-renewing Paddle subscription**, cancellable in two clicks (D9) at period end. | Paddle is subscription-native and, as seller, handles renewal notices and tax. |
| C5 | **The server creates the Paddle transaction** (price id from configuration, Maison order id and user public id in `custom_data`); Paddle.js opens that transaction id. The browser never chooses a price. | Server-owned money (OpenAPI rule "Monetary values exclusively server-owned approved terms"). |
| C6 | **Access is granted only from Paddle's own API record**, fetched by a worker after a verified webhook (or a reconciliation poll). The browser "checkout completed" callback only starts a poll. | Same rule as the Razorpay path: an acknowledgement is not payment success. |
| C7 | Paddle is the seller: **Maison issues no invoice for Paddle payments** (Paddle's invoice is the customer's document). Maison records gross, tax, Paddle fee and Paddle earnings per transaction; **Maison revenue for US/GB is Paddle's earnings (net)**, never gross, and tax is never Maison's revenue. | Merchant-of-record accounting. |
| C8 | Revenue and the 30% reinvestment record are **per currency**; no conversion. | No exchange-rate assumptions in the ledger. |
| C9 | Sandbox end-to-end runs on the deployed service, for **named staff qualifier accounts only** (`MAISON_SANDBOX_QUALIFIERS`), on test-only offers in test/sandbox mode, while free access stays on for everyone else. A local loopback rehearsal (no webhooks) is the fallback. | Real signed webhooks need the public HTTPS endpoint that Razorpay already uses; no new paid service. Owner yes needed before the variable is set (owner task OT3). |
| C10 | Reuse the existing outbox job kinds (`checkout_reconcile`, `payment_event_reconcile`, `order_payment_reconcile`, `refund_reconcile`, `subscription_reconcile`); billing branches on `provider` inside its handlers. | No change to `core/jobs.py` dispatch (Backend lane) and no new worker. |
| C11 | Webhook timestamp tolerance **300 seconds**; replays inside it are harmless because events are deduplicated by `event_id` and facts are re-fetched from the API. | Paddle's SDKs use a shorter window (reported as 5 s, unverified); 300 s absorbs clock skew and queueing on the single Render instance. |
| C12 | Paddle refunds are **full refunds only** in this phase, staff-approved through the existing refund review; partial adjustments stay in the Paddle dashboard and are reconciled as `review`. | Keeps one bounded mutation per refund proposal. |

### Open questions for the owner

**Owner answers (28 Nov 2026, binding):** O1 prepaid India Pass now (C3 stands); O2 **show the "Founding member" label and price lock in US/GB too** (this replaces the plain-label assumption below: US/GB offers carry the founding label exactly as India's); O3 approved: set `MAISON_SANDBOX_QUALIFIERS` for the owner's staff account only for the two runs, then remove it.

- **O1** India auto-renewal: is a prepaid month/year acceptable for India's Pass for now (C3), with Razorpay Subscriptions (UPI AutoPay / e-mandate) as a later, separately qualified task?
- **O2** Founding wording for US/GB: India's line is "Founding member: … your price stays the same for as long as you stay a member". The same price lock is true for US/GB subscriptions by construction (section 3.4). Show the "Founding member" label in US/GB too, or the plain "Earnalism Pass" label with the same price-lock sentence (this design assumes the plain label)?
- **O3** The qualifier exception (C9): approve setting `MAISON_SANDBOX_QUALIFIERS` on Render for the two sandbox runs, then removing it.

## 2. Current state (studied 28 Nov 2026)

- `billing/checkout.py` sells only `edition_purchase` offers, only `territory=='IN'` and `INR`, through `RazorpayClient` (orders API, server-created order, browser Checkout.js, HMAC callback, webhook `payment.captured`/`order.paid`, `fetch_payment` reconciliation). `free_purchase_guard()` refuses every new purchase while `FREE_ACCESS_ENABLED`.
- Recurring agreements: `Subscription`, `Mandate`, `BillingPlan` exist with strict guards (`maison_subscription_guard`, plan/offer immutability triggers) but **creation is disabled** (`POST /commerce/subscriptions` → `feature_disabled`); only cancellation of existing Razorpay agreements is wired (`subscriptions.cancel_existing`, `subscription_worker`).
- Founding plans (`billing/founding.py`): offers `founding-pass-month`/`founding-pass-year`, kind `one_time_pass`, formats `['audio','reader']`, INR, inactive until 8 audio titles and merchant approval. `founding_prices()` returns `None` unless INR.
- Territory: `request.territory` comes only from the Cloudflare-set `X-Maison-Country` header (`operations/middleware.py`); **no country is stored on the account**. `MAISON_ACCOUNT_MODES` makes US/GB `adult_only` (18+ declaration).
- Notices: `contracts/territory-notices.json` rows have `name` and `sections` only (no version). Privacy version is `PRIVACY_NOTICE_VERSION='earnalism-privacy-2026-11-21-india-v1'`; providers section in `web/legal.py` names Render, Neon, Cloudflare and Google only.
- Revenue (`billing/revenue.py`): Pass revenue = issued subscription invoices of `founding-pass-*`, INR only; other currencies listed separately; set-aside single currency.
- CSP (`operations/middleware.py`) adds Razorpay hosts only when `RAZORPAY_ENABLED`.
- Owner already has: Razorpay test key, secret and webhook secret on Render (webhook `payment.captured` + `order.paid` → `/api/v1/webhooks/razorpay`). `RAZORPAY_ENABLED` is off in production.

## 3. Markets and offers

### 3.1 Billing residence

A new account record, `BillingResidence` (Backend lane, `accounts/`): one row per user — `country` (ISO 3166-1 alpha-2), `declared_at`, `edge_country` (the trusted edge country at declaration), `notice_version`, `version`.

- Declared once, from the Pass page, by an explicit statement: "I live in the United States" (one radio per active paid market, nothing pre-selected), with the account notice version.
- Accepted only when `country == request.territory` (trusted edge) and `country in MAISON_SERVICE_TERRITORIES`. DB check: `country = edge_country` and `country ~ '^[A-Z]{2}$'`.
- Changing it is refused while the user has a paid order, an active/past-due subscription or a pending refund (guard trigger in billing's migration, since billing depends on accounts); otherwise a change is a new audited declaration.
- No address, date of birth or identity document is collected by Maison. Paddle collects billing address for tax.

### 3.2 Market resolution

`billing.markets.resolve_market(user, edge_territory) -> Market | None`:

1. user is active and verified; else `None`;
2. a `BillingResidence` exists; else `None` (the page asks for a declaration);
3. `residence.country == edge_territory`; else `None` (page says "Purchases are available from your country of residence");
4. `residence.country in MAISON_PAID_MARKETS` (configuration, default `IN,US,GB`); else `None` (free access, "no paid plan in your country yet");
5. returns `Market(code, provider, currency)` from the fixed table: `IN→('razorpay','INR')`, `US→('paddle','USD')`, `GB→('paddle','GBP')`.

At Paddle completion, `transaction.address.country_code` (via the customer address) must equal the order's market; a mismatch sets `fulfillment_status='review'` and queues refund review, never a grant.

### 3.3 Offers per market

| Code | Market | Provider | Kind | Price (minor) | Interval | Formats | Terms version |
|---|---|---|---|---|---|---|---|
| `founding-pass-month` | IN | razorpay | `one_time_pass` | INR 9900 | month (2592000 s prepaid) | audio, reader | `founding-pass-v1` (existing) |
| `founding-pass-year` | IN | razorpay | `one_time_pass` | INR 99900 | year (31536000 s prepaid) | audio, reader | `founding-pass-v1` (existing) |
| `pass-us-month` | US | paddle | `pass_subscription` | USD 399 | month | audio, reader | `pass-us-v1` |
| `pass-us-year` | US | paddle | `pass_subscription` | USD 3900 | year | audio, reader | `pass-us-v1` |
| `pass-gb-month` | GB | paddle | `pass_subscription` | GBP 349 (VAT incl.) | month | audio, reader | `pass-gb-v1` |
| `pass-gb-year` | GB | paddle | `pass_subscription` | GBP 3400 (VAT incl.) | year | audio, reader | `pass-gb-v1` |

US/GB offers and plans are created inactive by `market_pass ensure --market US|GB`, with `test_only=(PADDLE_ENV=='sandbox')` and `BillingPlan.provider_plan_id` = the Paddle price id from `PADDLE_PRICE_IDS[code]`. Going live = new live offer versions created by the same command with the live price ids (audited), then activation. No code change.

Price lock: an existing Paddle subscription is never moved to a newer price; a price change is a new offer version, a new Paddle price and a new plan (existing triggers already freeze plan and offer terms once subscribed). India: a returning founding member buys the offer version of their first paid founding order while it stays approved (`founding.offer_for(user, unit)`).

### 3.4 Database rules that enforce the behaviour

- `maison_offer_market_provider`: `(market='IN' AND currency='INR' AND provider='razorpay') OR (market='US' AND currency='USD' AND provider='paddle') OR (market='GB' AND currency='GBP' AND provider='paddle')`.
- `maison_offer_kind_provider`: `kind<>'pass_subscription' OR provider='paddle'`; `provider<>'paddle' OR kind='pass_subscription'`.
- Orders: `maison_order_provider` (`provider IN ('unconfigured','razorpay','paddle')`); `maison_order_market_currency` (same table as offers, for `provider<>'unconfigured'`); `provider='paddle' → provider_order_id IS NULL OR provider_order_id ~ '^txn_[a-z0-9]{26}$'`; `kind='renewal' → subscription_id IS NOT NULL`. `maison_order_snapshot_guard` gains `market`, `kind`, `subscription_id` as immutable.
- Payments: `provider='paddle' → tax_minor, fee_minor, earnings_minor, payout_currency, payout_earnings_minor NOT NULL AND tax_minor+fee_minor+earnings_minor = amount_minor` (identity to confirm against the first sandbox transaction, section 9); `provider='razorpay' → those fields NULL`; `verification_source` must match the provider (`razorpay_api_test|live`, `paddle_api_sandbox|live`, or `synthetic_test`).
- Subscriptions: `maison_subscription_active_period` becomes `status<>'active' OR (current_period_end IS NOT NULL AND ((provider='razorpay' AND mandate_id IS NOT NULL) OR (provider='paddle' AND provider_subscription_id ~ '^sub_[a-z0-9]{26}$' AND provider_customer_id ~ '^ctm_[a-z0-9]{26}$')))`; provider states add `trialing`, `past_due`, `canceled`.
- `BillingCustomer`: unique `(user, provider, mode)` and unique `provider_customer_id`.
- **No paid entitlement without a verified provider record** — trigger `maison_paid_entitlement_guard` (BEFORE INSERT/UPDATE on `maison_entitlement`): for `source IN ('one_time_order','subscription_invoice')` there must be a payment on `NEW.order_id` with status captured/partially_refunded and a provider verification source, or `synthetic_test` on a `test_only` order; `subscription_invoice` additionally needs `order.subscription_id`.
- Existing uniques keep provider ids unique: `maison_provider_payment_uq`, `maison_provider_event_uq`, `maison_subscription_provider_uq`, `maison_order.provider_order_id`.

Paddle id pattern `^<prefix>_[a-z0-9]{26}$` is taken from Paddle's published examples (e.g. `sub_01h04vsc0qhwtsbsxh3422wjs4`); Task 3 confirms it on the first sandbox records before the migration is released.

## 4. Paddle integration

### 4.1 Configuration (root, `config/settings.py`)

| Setting | Default | Rule |
|---|---|---|
| `PADDLE_ENABLED` | `false` | Off in production. |
| `PADDLE_ENV` | `sandbox` | `sandbox` or `live`; anything else refuses startup. |
| `PADDLE_API_KEY` | empty | Server-side only. Required when enabled. |
| `PADDLE_CLIENT_TOKEN` | empty | Public Paddle.js token; must start `test_` (sandbox) or `live_` (live). |
| `PADDLE_WEBHOOK_SECRETS` | from `PADDLE_WEBHOOK_SECRET`, `PADDLE_PREVIOUS_WEBHOOK_SECRET` | 1–2 values; required when enabled. |
| `PADDLE_PRICE_IDS` | `{}` | JSON `{offer_code: "pri_…"}` for this environment; every US/GB code must be present when enabled. |
| `PADDLE_LIVE_APPROVED` | `false` | `PADDLE_ENV=live` refuses startup unless true. |
| `MAISON_PAID_MARKETS` | `IN,US,GB` | Subset of service territories with a paid offer; unknown codes refuse startup. |
| `MAISON_SANDBOX_QUALIFIERS` | empty | Comma-separated staff emails; refused at startup if `PADDLE_ENV=live` or `RAZORPAY_MODE=live`. |

Fail closed: `billing.paddle.configuration()` raises `DomainError('provider_not_enabled', …, 503)` for any missing piece at request time, so checkout and webhooks refuse instead of pretending success. API base `https://sandbox-api.paddle.com` (sandbox) or `https://api.paddle.com` (live); header `Authorization: Bearer <key>`; JSON; 8-second deadline and 1 MiB body bound as in `RazorpayClient`; no automatic retry of a mutation.

### 4.2 Client (`billing/paddle.py`)

`PaddleClient` methods (each validates ids with `provider_id(value, prefix)`): `get_price(pri)`, `create_customer(email)` / `list_customers(email)` (reuse before create), `create_transaction(order, customer_id, price_id)`, `get_transaction(txn)`, `get_subscription(sub)`, `cancel_subscription(sub)` (`effective_from: next_billing_period`), `create_portal_session(ctm, [sub])`, `create_refund(txn, refund)` (adjustment `action: refund`, full), `get_adjustment(adj)` / `list_adjustments(txn)`.

`create_transaction` body: `items=[{price_id, quantity:1}]`, `customer_id`, `collection_mode: automatic`, `custom_data={maison_order_id, maison_user}`. The response must echo the same price id, currency and `custom_data.maison_order_id`. Amount rule at completion: for US (tax-exclusive) `details.totals.subtotal` equals the offer price and `total = subtotal + tax`; for GB (tax-inclusive) `details.totals.total` equals the offer price. Before tax is known (address not yet entered) no total is compared.

Before any checkout, `get_price(pri)` must return `status=active`, `unit_price.amount==str(offer.price_minor)`, `unit_price.currency_code==offer.currency`, `billing_cycle.interval==plan.interval_unit` and `frequency==1`, and `tax_mode` `external` for US prices and `internal` for GB prices (Paddle documents four values, `account_setting`, `external`, `internal`, `location`; `account_setting` and `location` are refused, so the rule never depends on a dashboard default); otherwise `provider_price_mismatch` (409). Results are not cached across requests.

### 4.3 Checkout flow

1. Pass page → member picks month/year → `POST /api/v1/commerce/orders` (existing `OrderInput`).
2. `create_order` checks: purchase gate (section 6), `resolve_market` equals `offer.market`, offer approved/active/not expired/test-only matches mode, terms version. Creates `Order(provider='paddle', market, kind='checkout', status='creating')` and a `checkout_reconcile` job (existing pattern, mutation marker before network).
3. Worker: ensure `BillingCustomer` (search by email, then create), verify price, `create_transaction`, store `provider_order_id=txn_…`, `status='created'`.
4. `order_data.checkout` for Paddle: `{provider:'paddle', environment:'sandbox'|'production', client_token, transaction_id}`; the commerce island loads `https://cdn.paddle.com/paddle/v2/paddle.js`, sets the sandbox environment when needed, initializes with the client token and opens `Paddle.Checkout.open({transactionId})`.
5. On the browser's checkout-completed event the island calls `POST /commerce/orders/{id}/verify` with no payment fields; the server queues/performs `get_transaction` reconciliation. Access appears only when the order's `fulfillment_status` is `granted`.

### 4.4 Webhooks (`POST /api/v1/webhooks/paddle`)

- CSRF-exempt, no auth, same bounded intake as Razorpay (1 MiB, problem+json errors).
- Header `Paddle-Signature: ts=<unix>;h1=<hex>` (several `h1` during rotation). Signed payload `"{ts}:{raw_body}"`, HMAC-SHA256 with each configured secret, constant-time compare against every `h1`; reject when `|now-ts|>300` (C11). Verified before JSON parsing.
- Body `{event_id: "evt_…", event_type, occurred_at, notification_id, data}`. Dedupe on `PaymentEvent(provider='paddle', provider_event_id=event_id)` with a content hash: SHA-256 of the canonical JSON of the parsed body without `notification_id`, because a Paddle replay is a new notification (new `notification_id`) for the same `event_id`. The same `event_id` with the same content is a duplicate (200, `duplicate: true`, no new receipt or job); the same `event_id` with different content is 409 `event_payload_mismatch`. The raw-body hash of the first delivery is kept on its job for audit. (Root ruling, Task 3 fix round 1, 29 Nov 2026; https://developer.paddle.com/api-reference/notifications/replay-notification.md.)
- Handled types: `transaction.completed` (grant path), `transaction.paid`/`transaction.payment_failed` (status only), `subscription.created`, `subscription.activated`, `subscription.updated`, `subscription.past_due`, `subscription.canceled`, `subscription.paused`/`resumed` (status only), `adjustment.created`/`adjustment.updated` (refund and chargeback). Others are acknowledged and recorded `event_not_supported` with no effect.
- The receipt stores only ids and the body hash (no raw payload retention), then a `payment_event_reconcile` job; the job re-fetches the transaction/subscription/adjustment from the API (C6) and applies through locked handlers. Out-of-order events are safe because every handler reads current API state.

### 4.5 Lifecycle and entitlements

- **First payment** (`transaction.completed`, `origin` web/api, our `custom_data.maison_order_id`): verify txn id = order's, `status=completed`, currency, subtotal/total rule, customer = our `BillingCustomer`, `custom_data.maison_user` = order's user public id, address country = market. Create `Payment(provider='paddle', provider_payment_id=txn, amount_minor=total, tax_minor, fee_minor, earnings_minor, payout_currency, payout_earnings_minor, verification_source='paddle_api_<env>')`, create or bind `Subscription(provider='paddle', provider_subscription_id=txn.subscription_id, provider_customer_id, plan, status='active', current_period_start/end from txn.billing_period)`, set `Order.subscription`, and one `Entitlement(source='subscription_invoice', scope='platform', formats=offer formats, valid_from=period start, valid_until=period end, grant_key='paddle-txn:<txn>')`.
- **Renewal** (`transaction.completed`, `origin=subscription_recurring`): find the subscription; create a `renewal` Order (operation id = uuid5 of the txn id, so a repeat is the same row), Payment and Entitlement for the new period; update the subscription period and `paid_through`.
- **past_due**: subscription status `past_due`; no new entitlement; the current one runs to its `valid_until` (no extension, no early cut).
- **canceled**: status `cancelled` at the effective date; entitlement keeps its earned end. Never shortened, except by refund or chargeback.
- **Mismatch** of amount, currency, customer, user, country or a completed txn for an expired/cancelled order: Payment recorded, `fulfillment_status='review'` or `refund_pending`, review job, no grant (same as `apply_capture`).
- No Maison invoice is issued for Paddle payments (C7).

### 4.6 Cancel, portal, refunds

- **Cancel (D9, two clicks)**: existing `POST /commerce/subscriptions/{id}/cancel` (`at_period_end: true`, fresh session ≤5 min) records intent and queues `subscription.cancel` with `provider='paddle'`; the worker calls `cancel_subscription` once (attempt marker first) and then reads `scheduled_change.action=='cancel'`. Paddle refuses changes within 30 minutes of the next billing date; that error becomes `awaiting_resolution` with a 30-minute poll and the account page says the request is recorded.
- **Customer portal**: `POST /api/v1/commerce/subscriptions/{id}/portal` (fresh session) returns a short-lived `{url}` from `create_portal_session` for updating the payment method and viewing Paddle invoices; `Cache-Control: no-store`; never stored.
- **Refunds**: member request and staff approval use the existing `Refund` review; for a Paddle payment the approved amount must equal the captured amount (C12). The worker creates the adjustment once (marker first), stores `provider_refund_id=adj_…`, and maps `pending_approval→pending`, `approved→processed`, `rejected→failed`. Processed full refund revokes that order's entitlement and, for a subscription's latest period, requests period-end cancellation. Chargeback adjustments (`action=chargeback`) revoke immediately and mark the order `review`.

## 5. India (Razorpay) changes

- `eligible()` accepts `one_time_pass` offers for market IN: no edition, platform scope; library authorization is applied per title at access time as today.
- `apply_capture` branches on `offer_snapshot['kind']=='one_time_pass'`: one `Entitlement(source='one_time_order', scope='platform', formats=['audio','reader'], valid_until=now+duration)`; sandbox invoice `SANDBOX-<order>` as today; live invoice only with the approved finance policy (unchanged).
- `founding_plans_open()` keeps meaning "purchasable in production"; the sandbox run uses test-only versions visible only to qualifiers.
- Live stays refused until `RAZORPAY_LIVE_APPROVED` and the finance policy (unchanged).

## 6. Purchase gate (one function for both providers)

`billing.gates.purchase_gate(user, offer) -> None` replaces `free_purchase_guard()`:

- free access off → allowed (subject to every other check);
- free access on → allowed only when the user is staff, verified, listed in `MAISON_SANDBOX_QUALIFIERS`, `offer.test_only` is true and the provider mode is test/sandbox; otherwise `free_access_enabled` (409).

`checkout_data` and the Pass page use the same gate, so no ordinary visitor sees a price or a payment button while free access is on.

## 7. Production safety

- Production keeps `MAISON_FREE_ACCESS=true`, `PADDLE_ENABLED=false`, `RAZORPAY_ENABLED=false` until the owner says otherwise.
- Startup refuses: Paddle enabled with missing key/token/secret/price ids; client token prefix not matching `PADDLE_ENV`; live without `PADDLE_LIVE_APPROVED`; qualifiers with any live mode.
- CSP adds `https://cdn.paddle.com` (script), `https://sandbox-buy.paddle.com` or `https://buy.paddle.com` (frame) and the matching API host (connect) only when Paddle is enabled. Any further host Paddle.js needs is taken from the sandbox run's CSP reports, not guessed.

## 8. Experience

Pass page (`templates/web/pass.html`, `web/views.py`, `client/commerce.tsx`), per resolved market, existing honesty rules (no countdowns, no pre-ticked boxes, no retention offers, real anchors with sources):

| State | Shows |
|---|---|
| Free access on (ordinary visitor) | Today's free-access page, unchanged. |
| No residence declared | "Where do you live?" with one radio per paid market, none selected, and the edge-country rule explained. |
| Residence ≠ edge country | "Purchases are available from your country of residence." No price. |
| BR/SG/MY/ID/PH/TH | Free access only: "There is no paid plan in your country yet." |
| IN | "INR 99 for a month or INR 999 for a year. Paid once; it does not renew." Founding wording only when `founding_plans_open()`. |
| US | "USD 3.99/month or USD 39/year, plus applicable sales tax calculated at checkout. Renews automatically until you cancel; cancel any time in Settings, access lasts to the end of the paid period. Sold by Paddle.com, our reseller and merchant of record." |
| GB | "GBP 3.49/month or GBP 34/year, VAT included. Renews automatically …" (same renewal and seller lines). |

Account page (`client/billing-history.tsx`): Paddle subscriptions show status, paid-through, "Cancel" (D9 two-step: "Review cancellation" → "Confirm cancellation request", password only if not fresh) and "Manage payment method" (portal link). India prepaid orders show the paid-through date and no cancel (nothing renews). Every string in `web/i18n.py` (English and Bengali).

US prices displayed by Maison are pre-tax; the Paddle overlay shows the computed tax before payment. Exact Paddle-required checkout/seller wording is confirmed in the sandbox run.

## 9. Notices, terms, revenue

- `contracts/territory-notices.json`: add `"version"` to every row (`<code>-notice-2026-11-28-v2` for US, GB, IN; `-v1` for the others); `config.territories.validate_territory_notices` requires it. US and GB rows add: Paddle.com is the merchant of record and reseller for Pass purchases, receives name, email, billing address/country and payment details directly, and is an independent controller for payment and tax; Maison receives order ids, amounts, tax and country. IN row adds Razorpay as payment processor for Pass purchases. `PRIVACY_NOTICE_VERSION` → `earnalism-privacy-2026-11-28-v2`. The providers section in `web/legal.py` names Paddle (US/GB) and Razorpay (IN) only for purchases.
- Terms (`web/legal.py`): the paid-plan section appears only when free access is off, and states renewal, cancellation, refunds per seller (Paddle's buyer terms for US/GB; Maison's for IN).
- Revenue (`billing/revenue.py`): `month_report` returns `by_currency={'INR': {...sources}, 'USD': {...}, 'GBP': {...}}`; Pass INR = issued invoices of IN Pass orders (prepaid, captured) not test-only; Pass USD/GBP = sum of `payout_earnings_minor` of non-test Paddle payments in the month, grouped by `payout_currency`, less processed refunds' earnings share (recorded from the adjustment's `payout_totals`). `pass_basis` per currency: `invoiced` (INR) / `paddle_earnings` (USD, GBP). Set-aside = 30% per currency; `ReinvestmentEntry.currency` added; spends checked against set-asides of the same currency.

## 10. Sandbox qualification

Two attended commands write evidence JSON (no secrets, buyer email as sha256) under `docs/evidence/`:

- `qualify_razorpay_sandbox` → `docs/evidence/razorpay-sandbox-pass-<date>.json`: preflight → order for `founding-pass-month` test version → buyer pays with a Razorpay test method at `/en/checkout/<id>/` → signed webhook → capture → platform entitlement and `SANDBOX-` invoice → staff refund → Razorpay test refund processed → entitlement revoked → live mode still refused.
- `qualify_paddle_sandbox --market US|GB` → `docs/evidence/paddle-sandbox-<market>-<date>.json`: preflight (price check) → order → buyer pays in the Paddle overlay with Paddle's sandbox test card → `transaction.completed` webhook verified → Payment with tax/fee/earnings (records whether `tax+fee+earnings==total`) → subscription active and entitlement to period end → portal link opens → two-click cancel → `scheduled_change` cancel observed → staff full refund → adjustment approved (sandbox) → entitlement revoked → live mode still refused.

Each step records `passed | failed | needs_owner | not_observed`; a renewal is `not_observed` in sandbox (covered by mocked tests). Local fixture success does not certify a live merchant.

## 11. Owner-only tasks

| # | Task | Needed for |
|---|---|---|
| OT1 | Create a Paddle **sandbox** account; create product "Earnalism Pass" with the four prices (USD 3.99/mo, USD 39/yr tax-exclusive; GBP 3.49/mo, GBP 34/yr tax-inclusive); create a notification destination for `https://theearnalism.com/api/v1/webhooks/paddle` with the event types in 4.4; enter API key, client-side token and the destination secret through the secure credential form (never chat). | Paddle sandbox run |
| OT2 | Set `RAZORPAY_ENABLED=true` (test mode) on Render for the India run, and add Razorpay webhook events `refund.processed` if refunds are to be observed by webhook. | Razorpay sandbox run |
| OT3 | Approve `MAISON_SANDBOX_QUALIFIERS` (O3) and act as, or name, the attended buyer. | Both runs |
| OT4 | Later, for live: Paddle seller account verification (business, identity, bank), website and domain approval in Paddle, live API key/client token/secret, live prices. | Live US/GB |
| OT5 | Later, for live: Razorpay live merchant approval, live keys, finance and tax policy (`MERCHANT_FINANCE_POLICY`), `RAZORPAY_LIVE_APPROVED`. | Live India |
| OT6 | Later: switch off `MAISON_FREE_ACCESS` (or keep it on and decide per market). | Real charging |
| OT7 | Answer O1, O2, O3. | This build |

## 12. Not verified in this session

`developer.paddle.com` was not reachable from this session's network; Paddle facts are from search summaries of Paddle's own pages and must be confirmed in Task 3 against the docs and the first sandbox records: signature header and signed payload (search-confirmed), 300 s tolerance (our choice), event names and body shape, id pattern, `tax+fee+earnings` identity, API key format, sandbox test card, CSP hosts, `tax_mode` values, portal-session response shape, adjustment request fields (`action`, `type`), 30-minute change window (search-confirmed).

## 13. Non-goals

Razorpay recurring mandates; paid offers outside IN/US/GB; currency conversion; Maison-issued US/GB invoices or tax filing; coupons, trials, family plans; any change to the publication whitelist; live charging.
