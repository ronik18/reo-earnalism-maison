# Paying Accounts for India, US and UK Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Let verified members in India (Razorpay, INR, prepaid Pass) and the United States and United Kingdom (Paddle as merchant of record, USD/GBP, auto-renewing Pass) buy the Earnalism Pass, proven end to end in Razorpay test mode and Paddle sandbox, while production keeps free access on and every provider switched off.

**Architecture:** Everything stays inside the Django app. `billing` gains a market table, a Paddle adapter mirroring `billing/razorpay.py`, a signed Paddle webhook receipt and provider branches inside the existing outbox handlers (no new job kinds, no new worker). `accounts` gains a declared billing residence. Database checks and triggers make the market/provider/currency pairing, Paddle tax fields and "no paid entitlement without a verified provider record" real constraints. Two attended management commands record sandbox evidence.

**Tech Stack:** Python 3.13, Django 5.2, PostgreSQL 18 (Neon in production, local on port 55433 for tests), `http.client` HTTPS adapters (no provider SDK), React/TypeScript commerce island (`client/commerce.tsx`), Paddle.js v2, Razorpay Checkout.js.

**Spec:** `docs/superpowers/specs/2026-11-28-paying-accounts-in-us-gb-design.md` (owner decisions P1–P4; Claude's calls C1–C12; open questions O1–O3).

## Global Constraints

- Owner decisions 28 Nov 2026: build India + US/UK paying accounts now; Paddle as merchant of record for US/GB only (owner-approved baseline deviation); Razorpay stays the India provider.
- Prices (minor units): IN `founding-pass-month` INR `9900`, `founding-pass-year` INR `99900` (existing); US `pass-us-month` USD `399`, `pass-us-year` USD `3900` (tax added at checkout); GB `pass-gb-month` GBP `349`, `pass-gb-year` GBP `3400` (VAT included).
- Market → provider → currency is fixed: `IN → razorpay → INR`, `US → paddle → USD`, `GB → paddle → GBP`. BR, SG, MY, ID, PH, TH have no paid offer.
- Market comes from the account's declared residence, accepted only when it equals the trusted edge country (`request.territory`) at declaration and at checkout; never from IP alone.
- Build + sandbox only: production keeps `MAISON_FREE_ACCESS=true`, `PADDLE_ENABLED=false`, `RAZORPAY_ENABLED=false`. Going live is configuration plus an audited command, never a code change.
- Fail closed: missing or mismatched configuration refuses checkout or webhook intake with a `DomainError`; nothing reports success without a provider record fetched from the provider API.
- Access is granted only by a worker after reading the provider's API record (`fetch_payment` / `get_transaction`); browser callbacks and webhook acknowledgements never grant.
- Paddle payments: Maison issues no invoice; Maison revenue is Paddle `earnings` in payout currency; tax is never Maison revenue.
- Revenue and the 30% reinvestment set-aside (`MAISON_REINVEST_SHARE_PERCENT`) are per currency, never converted.
- Webhook verification: Paddle `Paddle-Signature: ts=…;h1=…`, HMAC-SHA256 over `"{ts}:{raw_body}"`, any matching `h1`, tolerance `300` seconds, before JSON parsing; dedupe on `event_id`.
- No real network in tests: every provider call is patched (`patch('billing.paddle.PaddleClient')`, `patch('billing.checkout.RazorpayClient')`).
- Patching convention (preflight F21): Paddle code calls the client **through its module** (`from . import paddle` … `paddle.PaddleClient()`, never `from .paddle import PaddleClient`), so the single patch target for every Paddle test is `billing.paddle.PaddleClient`. Adapter-level tests patch the transport `http.client.HTTPSConnection` (shared by both adapters through `billing/provider_http.py`). Razorpay keeps its existing target `billing.checkout.RazorpayClient`.
- No mutation is retried blindly: persist an attempt marker before each provider POST; an unknown outcome becomes `awaiting_resolution` and a GET-only reconciliation.
- Copy rules: no countdowns, no pre-ticked boxes, no retention offers; D9 cancel = "Review cancellation" then "Confirm cancellation request" (password only when the session is not fresh); every string in `web/i18n.py` in English and Bengali.
- Secrets only via the secure credential form or Render environment, never chat, repository or evidence files.
- Lane ownership (AGENTS.md): Media/commerce = `billing/`, `library/`, `learning/`; Backend = `accounts/`, `reader/`, `core/`; Frontend = `client/`, `web/`, `templates/`, `static/`; Root = `config/`, `contracts/`, `operations/`, `docs/`, dependencies and all commits. Interface changes are sent to the owning lane before editing.
- Test command (`$TEST <labels>`): `MAISON_ENV=test MAISON_TEST_DB_NAME=maison_test_pay_<task> DATABASE_URL='postgres://maison@127.0.0.1:55433/maison?sslmode=disable' .venv/bin/python manage.py test <labels> --noinput`, a distinct `MAISON_TEST_DB_NAME` per concurrent run.

## Review Focus

1. A verified Paddle `transaction.completed` whose `custom_data.maison_user` or customer id belongs to another member, or whose amount/currency differs from the order: payment recorded, `fulfillment_status='review'`, no entitlement. Test in Task 5 (`test_completed_txn_for_other_user_goes_to_review`).
2. A member whose residence is US but who checks out from a GB edge, or whose Paddle billing address country is GB: checkout refused / completion held for review and refund. Tests in Task 2 (`test_edge_mismatch_resolves_no_market`) and Task 5 (`test_address_country_mismatch_holds_for_review`).
3. Out-of-order and duplicate events: `subscription.updated` before `transaction.completed`, the same `event_id` twice, a reused `event_id` with a different body. Tests in Task 3 (`test_reused_event_id_with_new_body_is_409`) and Task 5 (`test_subscription_event_before_transaction_waits_then_applies`).
4. Free access on and a non-qualifier member: no order, no checkout data, no price on the Pass page in any market. Tests in Task 4 (`test_free_access_blocks_non_qualifier_everywhere`) and Task 9 (`test_free_access_page_unchanged_for_us_member`).
5. `PADDLE_PRICE_IDS` pointing at a price with a different amount, currency, interval or tax mode (or a live price in sandbox): checkout refused before any transaction is created. Test in Task 5 (`test_price_mismatch_refuses_before_transaction`).

---

### Task 1: Market-aware billing schema and integrity triggers (Media/commerce)

**Files:**
- Modify: `billing/models.py` (Offer, Order, Payment, PaymentEvent, Entitlement constraints; new `BillingCustomer`)
- Modify: `billing/subscription_models.py` (Subscription fields and constraints)
- Modify: `billing/revenue_models.py` (`ReinvestmentEntry.currency`)
- Create: `billing/migrations/0016_markets_and_paddle.py` (schema + RunSQL triggers)
- Create: `billing/markets.py` (constants only in this task)
- Modify: `billing/test_founding.py` (`test_non_inr…` uses a valid US offer pairing), `web/test_pass_page.py::test_non_inr_founding_offer_hides_the_wording` (same; send to Frontend lane)
- Test: `billing/test_market_schema.py`

**Interfaces:**
- Produces `billing.markets.MARKETS: dict[str, tuple[str, str]] = {'IN': ('razorpay','INR'), 'US': ('paddle','USD'), 'GB': ('paddle','GBP')}`.
- Produces fields: `Offer.market` (`CharField(2)`, default `'IN'`), `Offer.provider` (`CharField(16)`, default `'razorpay'`), Offer kind choice `'pass_subscription'`; `Order.market` (`CharField(2)`, default `'IN'`), `Order.kind` (`'checkout'|'renewal'`, default `'checkout'`), `Order.subscription` (FK `billing.Subscription`, null, `related_name='cycle_orders'`); `Payment.tax_minor`, `fee_minor`, `earnings_minor`, `payout_earnings_minor` (`PositiveBigIntegerField(null=True)`), `Payment.payout_currency` (`CharField(3, null=True)`), `Payment.billing_country` (`CharField(2, blank=True, default='')`); `PaymentEvent.event_type` (`CharField(64, blank=True)`); `Subscription.provider_customer_id` (`CharField(128, blank=True, default='')`), `Subscription.market` (`CharField(2)`, default `'IN'`); `ReinvestmentEntry.currency` (`CharField(3)`, default `'INR'`).
- Produces model `BillingCustomer(id UUID, user FK, provider, mode ('test'|'live'), provider_customer_id unique, created_at)`, `db_table='maison_billing_customer'`, unique `(user, provider, mode)`.
- Produces constraint names (spec 3.4): `maison_offer_market_provider`, `maison_offer_kind_provider`, `maison_order_provider`, `maison_order_market_currency`, `maison_order_paddle_txn`, `maison_order_renewal_subscription`, `maison_payment_paddle_amounts`, `maison_payment_razorpay_no_tax`, `maison_payment_verification_source`, `maison_subscription_active_period` (replaced), `maison_subscription_provider_state` (adds `trialing`, `past_due`, `canceled`), `maison_reinvest_set_aside_once` (now `fields=['month','currency']`), triggers `maison_paid_entitlement_guard` and updated `maison_order_snapshot_guard` / `maison_subscription_offer_guard` (add `market`, `provider`, `kind`, `subscription_id` to the immutable tuples).
- `Offer.save` frozen tuple adds `'market','provider'`.

- [ ] **Step 1: Write failing tests** in `billing/test_market_schema.py` (`TransactionTestCase` where a trigger fires at commit; each asserts `IntegrityError` inside `transaction.atomic()`):
  - `test_offer_market_provider_currency_pairs`: `Offer(market='US', currency='USD', provider='paddle', kind='pass_subscription')` saves; `(US, INR, paddle)`, `(IN, INR, paddle)`, `(GB, USD, paddle)` each raise `IntegrityError`.
  - `test_pass_subscription_only_on_paddle`: `(IN, INR, razorpay, kind='pass_subscription')` raises.
  - `test_paddle_order_needs_txn_id_shape`: `Order(provider='paddle', provider_order_id='order_X')` raises; `'txn_' + 'a'*26` saves.
  - `test_renewal_order_needs_subscription`: `Order(kind='renewal', subscription=None)` raises.
  - `test_paddle_payment_requires_tax_fee_earnings_summing_to_amount`: amount `432`, tax `33`, fee `55`, earnings `344` saves; earnings `300` raises; missing `tax_minor` raises; Razorpay payment with `tax_minor=1` raises.
  - `test_verification_source_matches_provider`: Paddle payment with `verification_source='razorpay_api_test'` raises.
  - `test_paddle_active_subscription_needs_ids_not_mandate`: `Subscription(provider='paddle', status='active', mandate=None, provider_subscription_id='sub_'+'a'*26, provider_customer_id='ctm_'+'b'*26, current_period_start/end set)` saves; with `provider_customer_id=''` raises; Razorpay active without mandate still raises.
  - `test_paid_entitlement_needs_verified_payment`: inserting `Entitlement(source='one_time_order', order=<order without payment>)` raises; with a `razorpay_api_test` captured payment saves; with `synthetic_test` on a non-`test_only` order raises.
  - `test_subscription_invoice_entitlement_needs_cycle_order`: `source='subscription_invoice'` on an order with `subscription=None` raises.
  - `test_order_market_is_immutable`: updating `Order.market` raises (snapshot guard).
  - `test_set_aside_once_per_month_and_currency`: INR and USD set-asides for the same month both save; a second USD one raises.
- [ ] **Step 2: Run** `$TEST billing.test_market_schema` → FAIL (`FieldError`/no such column).
- [ ] **Step 3: Implement** the fields, constraints, `BillingCustomer` and migration `0016` (AddField with defaults so existing rows stay valid; RunSQL `CREATE OR REPLACE FUNCTION` for the two updated guards plus the new `maison_paid_entitlement_guard`, each with a reverse). Update the two existing tests that set an INR founding offer to `currency='USD'` so they set `market='US', provider='paddle', kind` unchanged → now expect `IntegrityError`, and add a separate valid US offer for the "hides the wording" assertion.
- [ ] **Step 4: Run** `$TEST billing.test_market_schema billing web.test_pass_page` → PASS; `.venv/bin/python manage.py makemigrations --check --dry-run` → "No changes detected".
- [ ] **Step 5: Commit** (root commits) `git add billing/ web/test_pass_page.py && git commit -m "Billing: market, provider and Paddle tax schema with entitlement guard"`

### Task 2: Billing residence, market resolution and market offers (Backend + Media/commerce)

**Files:**
- Modify: `accounts/models.py` (`BillingResidence`), Create: `accounts/migrations/0008_billing_residence.py`, Create: `accounts/residence.py` (Backend lane)
- Modify: `accounts/urls.py`, `accounts/views.py` (`/api/v1/me/billing-residence`) (Backend lane)
- Modify: `billing/markets.py`; Create: `billing/market_pass.py`, `billing/management/commands/market_pass.py`; Modify: `billing/founding.py` (`offer_for`)
- Create: `billing/migrations/0017_residence_lock.py` (trigger `maison_residence_lock_guard` on `maison_billing_residence`)
- Test: `accounts/test_billing_residence.py`, `billing/test_markets.py`

**Interfaces:**
- Produces `accounts.models.BillingResidence(user OneToOne PK, country CharField(2), edge_country CharField(2), declared_at, notice_version CharField(64), version)`, `db_table='maison_billing_residence'`, check `maison_residence_edge_match` (`country = edge_country`, `country ~ '^[A-Z]{2}$'`).
- Produces `accounts.residence.declare(user, country: str, edge_territory: str, notice_version: str) -> BillingResidence` raising `DomainError('residence_edge_mismatch', 422)`, `('residence_unavailable', 422)` (country not in `MAISON_SERVICE_TERRITORIES`), `('residence_locked', 409)`; audited `account.billing_residence_declared`. Constant `RESIDENCE_NOTICE_VERSION='billing-residence-v1'`.
- API: `GET|PUT /api/v1/me/billing-residence` body `{country, notice_version}` → `{country, declared_at, version}`; PUT uses `request.territory` as edge.
- Produces `billing.markets.Market` (`NamedTuple(code: str, provider: str, currency: str)`) and `resolve_market(user, edge_territory: str) -> Market | None` (spec 3.2; reads `settings.MAISON_PAID_MARKETS`).
- Produces `billing.market_pass.SPECS: dict[str, dict]` for `pass-us-month|year`, `pass-gb-month|year` (spec 3.3 values, `formats=['audio','reader']`, `duration_seconds` `2592000`/`31536000`); `ensure_market_plans(actor, market: str) -> dict[str, BillingPlan]` (inactive, `test_only=(settings.PADDLE_ENV=='sandbox')`, `provider_plan_id=settings.PADDLE_PRICE_IDS[code]`, refuses `PADDLE_PRICE_ID_MISSING`); `activate_market_plans(actor, market) -> None` (needs `merchant_approved_at` on each plan, `MARKET_MERCHANT_UNAPPROVED`); `market_plans_open(market, *, include_test=False) -> bool`; `market_prices(market) -> dict[str, int] | None`.
- Produces `billing.founding.offer_for(user, unit: str) -> Offer` (first paid founding order's offer version if still approved and active, else latest).
- Command: `market_pass ensure|status|activate --market US|GB --by <staff email>`.

- [ ] **Step 1: Write failing tests.**
  - `accounts/test_billing_residence.py`: `test_declaration_requires_matching_edge` (`declare(user,'US','GB',…)` → `residence_edge_mismatch`, no row), `test_declaration_outside_service_territories_refused` (`'CA'` → `residence_unavailable`), `test_declaration_is_audited_and_versioned` (AuditEvent `account.billing_residence_declared` with `country='US'`, `edge_country='US'`), `test_db_rejects_country_edge_mismatch` (raw create with `country='US', edge_country='GB'` → `IntegrityError`), `test_api_put_uses_trusted_edge` (request body country `US`, `request.territory='GB'` → 422).
  - `billing/test_markets.py`: `test_resolve_market_table` (IN→`Market('IN','razorpay','INR')`, US→paddle/USD, GB→paddle/GBP), `test_no_residence_resolves_none`, `test_edge_mismatch_resolves_no_market` (residence US, edge GB → `None`), `test_other_active_regions_have_no_market` (each of BR, SG, MY, ID, PH, TH → `None`), `test_paid_markets_setting_can_switch_a_market_off` (`MAISON_PAID_MARKETS=('IN',)` → US `None`), `test_residence_locked_after_paid_order` (paid order exists → `declare` raises `residence_locked`; raw UPDATE raises `IntegrityError`), `test_market_plans_created_inactive_with_configured_price_ids` (prices `399, 3900, 349, 3400`; `provider_plan_id=='pri_'+…` from settings; `approved=False`, `active=False`), `test_missing_price_id_refuses` (`PADDLE_PRICE_ID_MISSING`), `test_activation_needs_merchant_approval`, `test_founding_member_keeps_first_offer_version` (first paid order on v1 at 9900; v2 at 12900 created and active; `offer_for(user,'month').price_minor == 9900`; a new member gets 12900).
- [ ] **Step 2: Run** `$TEST accounts.test_billing_residence billing.test_markets` → FAIL.
- [ ] **Step 3: Implement** (Backend lane: accounts pieces; Media/commerce lane: billing pieces; root adds `MAISON_PAID_MARKETS` and `PADDLE_PRICE_IDS`/`PADDLE_ENV` settings stubs in `config/settings.py`, validated in Task 3).
- [ ] **Step 4: Run** `$TEST accounts billing` → PASS.
- [ ] **Step 5: Commit** `git commit -m "Accounts and billing: declared billing residence, market resolution and US/GB Pass plans"`

### Task 3: Paddle configuration, client and signed webhook intake (Root + Media/commerce)

**Files:**
- Modify: `config/settings.py` (Paddle settings, `MAISON_SANDBOX_QUALIFIERS`, startup validation) (Root)
- Create: `config/payments.py` (pure validators importable before settings) (Root)
- Modify: `operations/middleware.py` (`content_security_policy` Paddle hosts) (Root)
- Create: `billing/paddle.py`, `billing/paddle_webhooks.py`; Modify: `billing/urls.py` (`webhooks/paddle`), `billing/views.py` (`paddle_webhook`)
- Create: `billing/fixtures/paddle/*.json` (synthetic, fictional ids, shapes per spec 4.4; replaced by redacted sandbox captures in Task 8)
- Test: `billing/test_paddle_client.py`, `billing/test_paddle_webhooks.py`, `operations/test_paddle_config.py`

**Interfaces:**
- Produces settings `PADDLE_ENABLED`, `PADDLE_ENV`, `PADDLE_API_KEY`, `PADDLE_CLIENT_TOKEN`, `PADDLE_WEBHOOK_SECRETS: tuple[str, ...]`, `PADDLE_PRICE_IDS: dict[str,str]`, `PADDLE_LIVE_APPROVED`, `MAISON_PAID_MARKETS: tuple[str,...]`, `MAISON_SANDBOX_QUALIFIERS: frozenset[str]` (casefolded emails).
- Produces `config.payments.validate_paddle(enabled, env, api_key, client_token, secrets, price_ids, live_approved, required_codes) -> None` raising `ImproperlyConfigured`; `validate_qualifiers(qualifiers, paddle_env, razorpay_mode) -> frozenset[str]`.
- Produces `billing.paddle.configuration() -> tuple[str, str, str]` (`env`, `api_key`, `client_token`; raises `DomainError('provider_not_enabled', 503)`), `API_HOSTS={'sandbox':'sandbox-api.paddle.com','live':'api.paddle.com'}`, `provider_id(value, prefix) -> str` (`^{prefix}_[a-z0-9]{26}$`, else `invalid_provider_identity` 422), `class PaddleClient` with the methods in spec 4.2 (each returns the `data` object; non-2xx → `provider_request_failed` with `provider_http_status`; transport/timeout/oversize → `provider_outcome_unknown`).
- Produces `billing.paddle_webhooks.verify_signature(raw: bytes, header: str | None, secrets: tuple[str, ...], now: int) -> None` (raises `invalid_webhook` 400, `invalid_webhook_signature` 400, `webhook_timestamp_out_of_range` 400, `provider_not_enabled` 503) and `receive_event(data: dict, body_sha256: str) -> dict` creating `PaymentEvent(provider='paddle', provider_event_id=data['event_id'], event_type=…)` and a `payment_event_reconcile` job with payload `{provider:'paddle', event_id, body_sha256, event_type, resource_id}` (`resource_id` = `data.id` validated by type prefix: `txn`, `sub`, `adj`); unsupported types → job `blocked` with `event_not_supported`.
- Route: `POST /api/v1/webhooks/paddle` (CSRF-exempt, `auth=False`).

- [ ] **Step 1: Write failing tests.**
  - `operations/test_paddle_config.py`: `test_enabled_without_secret_refuses_startup`, `test_client_token_must_match_env` (`live_x` with sandbox → `ImproperlyConfigured`), `test_live_requires_live_approved`, `test_missing_price_id_for_market_refuses`, `test_qualifiers_refused_with_live_mode`, `test_csp_adds_paddle_hosts_only_when_enabled` (sandbox → `https://cdn.paddle.com` in `script-src`, `https://sandbox-buy.paddle.com` in `frame-src`, `https://sandbox-api.paddle.com` in `connect-src`; disabled → none of them).
  - `billing/test_paddle_client.py` (patch `http.client.HTTPSConnection`): `test_sandbox_host_and_bearer_header` (host `sandbox-api.paddle.com`, `Authorization: Bearer <key>`), `test_non_2xx_is_request_failed_with_status`, `test_timeout_is_outcome_unknown`, `test_response_over_1mib_is_outcome_unknown`, `test_provider_id_pattern` (`sub_`+26 lowercase ok; uppercase, wrong prefix, 25 chars → 422), `test_cancel_uses_next_billing_period` (body `{"effective_from":"next_billing_period"}` to `/subscriptions/<id>/cancel`), `test_refund_adjustment_body` (`action:'refund'`, `transaction_id`, `reason`, full).
  - `billing/test_paddle_webhooks.py`: `test_valid_signature_accepted` (`h1=hmac(secret, f"{ts}:".encode()+raw)`), `test_any_h1_during_rotation_accepted` (header `ts=…;h1=bad;h1=good`), `test_previous_secret_accepted`, `test_tampered_body_rejected`, `test_timestamp_outside_300s_rejected` (`ts=now-301`), `test_missing_header_rejected`, `test_reused_event_id_with_new_body_is_409` (`event_payload_mismatch`), `test_duplicate_event_is_single_job`, `test_unsupported_event_recorded_without_effect` (job `blocked`, `error_code='event_not_supported'`, no Payment), `test_view_verifies_before_parsing` (invalid JSON with bad signature → `invalid_webhook_signature`, not a JSON error), `test_disabled_paddle_returns_503`.
- [ ] **Step 2: Run** `$TEST operations.test_paddle_config billing.test_paddle_client billing.test_paddle_webhooks` → FAIL.
- [ ] **Step 3: Implement.** `PaddleClient.request` copies `RazorpayClient.request`'s deadline/size logic with host from `API_HOSTS[env]` and `Paddle-Version: 1` header. Verify unverified Paddle facts (spec section 12) against developer.paddle.com before merging; record each in the commit body as confirmed or changed.
- [ ] **Step 4: Run** `$TEST operations billing` → PASS.
- [ ] **Step 5: Commit** `git commit -m "Payments: Paddle configuration, adapter and signed webhook receipts (disabled by default)"`

### Task 4: One purchase gate and the India prepaid Pass (Media/commerce)

**Files:**
- Create: `billing/gates.py`
- Modify: `billing/checkout.py` (`eligible`, `create_order`, `process_checkout` use the gate and markets; accept `one_time_pass` for IN), `billing/services.py` (`apply_capture` platform branch; `checkout_data` uses the gate)
- Test: `billing/test_india_pass.py`, `billing/test_purchase_gate.py`

**Interfaces:**
- Consumes `resolve_market` (Task 2), `founding.offer_for` (Task 2), `MAISON_SANDBOX_QUALIFIERS` (Task 3).
- Produces `billing.gates.purchase_gate(user, offer) -> None` (spec section 6; raises `DomainError('free_access_enabled', …, 409)`) and `billing.gates.provider_mode(provider: str) -> str` (`'test'|'live'` for razorpay, `'sandbox'|'live'` for paddle).
- `eligible(user, offer, territory, allow_existing=False)` now: gate, `resolve_market(user, territory)` must equal `offer.market` (`region_unavailable` 403), then provider-specific checks; for `one_time_pass` no edition is required.
- `apply_capture` grants `Entitlement(grant_key=f'order:{order.id}', source='one_time_order', scope='platform', edition=None, formats=snapshot['formats'], valid_until=now+duration)` when `offer_snapshot['kind']=='one_time_pass'`; `create_order` adds `'kind'` and `'market'` to the snapshot and sets `Order.market`.

- [ ] **Step 1: Write failing tests** (patch `billing.checkout.RazorpayClient`; settings `RAZORPAY_ENABLED=True, RAZORPAY_MODE='test', RAZORPAY_KEY_ID='rzp_test_fixture', …`):
  - `billing/test_purchase_gate.py`: `test_free_access_blocks_non_qualifier_everywhere` (`FREE_ACCESS_ENABLED=True`: `create_order` → `free_access_enabled`; `checkout_data(order)` is `None`; no `Order` row), `test_qualifier_can_buy_test_offer_while_free_access_on` (staff verified email in `MAISON_SANDBOX_QUALIFIERS`), `test_qualifier_cannot_buy_live_offer` (`offer.test_only=False` → `free_access_enabled`), `test_non_staff_listed_email_is_not_a_qualifier`.
  - `billing/test_india_pass.py`: `test_in_member_orders_founding_month_pass` (order `total_minor=9900`, `currency='INR'`, `market='IN'`, snapshot `kind='one_time_pass'`), `test_us_resident_cannot_buy_india_pass` (`region_unavailable`), `test_capture_grants_platform_entitlement_for_term` (after mocked captured payment: one entitlement, `scope='platform'`, `formats==['audio','reader']`, `valid_until - valid_from == timedelta(seconds=2592000)`, sandbox invoice number starts `SANDBOX-`), `test_platform_entitlement_unlocks_audio_on_any_live_title` (`has_entitlement(user, revision, 'audio')` true), `test_refund_revokes_pass` (full processed refund → entitlement `revoked_at` set), `test_live_india_still_refused_without_approval` (`RAZORPAY_MODE='live'`, no `RAZORPAY_LIVE_APPROVED` → `provider_not_enabled`).
- [ ] **Step 2: Run** `$TEST billing.test_purchase_gate billing.test_india_pass` → FAIL.
- [ ] **Step 3: Implement**; keep `free_purchase_guard` as a thin alias that raises the same code for callers outside billing until they move.
- [ ] **Step 4: Run** `$TEST billing web` → PASS (existing `test_live_mode`, `test_checkout`, `web.test_free_pass` unchanged).
- [ ] **Step 5: Commit** `git commit -m "Billing: single purchase gate and India prepaid Pass through Razorpay"`

### Task 5: Paddle checkout, transaction reconciliation and subscription lifecycle (Media/commerce)

**Files:**
- Create: `billing/paddle_checkout.py`, `billing/paddle_lifecycle.py`
- Modify: `billing/checkout.py` (`create_order`, `process_checkout`, `process_payment_event`, `process_order_reconcile` branch on provider), `billing/services.py` (`checkout_data` Paddle shape), `billing/views.py` (`verify_payment` for Paddle orders takes an empty body), `billing/subscriptions.py` (`subscription_data` adds `provider`, `manage_available`)
- Test: `billing/test_paddle_checkout.py`, `billing/test_paddle_lifecycle.py`

**Interfaces:**
- Consumes `PaddleClient` (Task 3), `resolve_market`, `ensure_market_plans` (Task 2), `purchase_gate` (Task 4), schema (Task 1).
- Produces `billing.paddle_checkout.prepare_transaction(job) -> dict` (called by `process_checkout` for `order.provider=='paddle'`; marker `provider_create_attempted` before POST; on retry with marker, `list_transactions` by `custom_data`-matched customer is **not** assumed: an attempted-but-unknown create returns `awaiting_resolution`).
- Produces `billing.paddle_checkout.verify_price(client, plan: BillingPlan, offer: Offer) -> dict` raising `provider_price_mismatch` (409) per spec 4.2.
- Produces `billing.paddle_checkout.ensure_customer(client, user, mode) -> BillingCustomer`.
- Produces `checkout_data(order)` for Paddle: `{'provider':'paddle','environment':'sandbox'|'production','client_token':str,'transaction_id':str,'amount':{…}}`.
- Produces `billing.paddle_lifecycle.apply_transaction(txn: dict, *, event_id: str | None, event_hash: str | None) -> dict` (first payment and renewal, spec 4.5) and `apply_subscription(sub: dict) -> dict` (status/period sync only; never grants), `verification_source='paddle_api_'+env`.
- Status map (`Subscription.status` ← Paddle `status`): `active→active`, `trialing→pending`, `past_due→past_due`, `paused→paused`, `canceled→cancelled`; `provider_status` stores Paddle's value.

- [ ] **Step 1: Write failing tests** (patch `billing.paddle.PaddleClient`; fixtures from `billing/fixtures/paddle/`; settings `PADDLE_ENABLED=True, PADDLE_ENV='sandbox'`, prices configured; `FREE_ACCESS_ENABLED=False`):
  - `test_paddle_checkout.py`: `test_us_member_gets_paddle_transaction` (order `provider='paddle'`, `currency='USD'`, `total_minor=399`; after job `provider_order_id` = fixture txn; `checkout_data` has `transaction_id` and `client_token` starting `test_`; `create_transaction` called once with `custom_data == {'maison_order_id': str(order.id), 'maison_user': str(user.public_id)}`), `test_gb_member_gets_gbp_offer` (`349`), `test_price_mismatch_refuses_before_transaction` (price fixture amount `"499"` → `provider_price_mismatch`, `create_transaction` not called; repeat for currency `EUR`, interval `month` vs year plan, `tax_mode='account_setting'`), `test_customer_reused_not_duplicated` (second order → `create_customer` not called), `test_unknown_create_outcome_is_not_retried` (first call raises `provider_outcome_unknown`; rerun → `awaiting_resolution`, `create_transaction.call_count == 1`), `test_browser_verify_only_reconciles` (`POST verify` with empty body → `get_transaction` called; no entitlement unless txn `completed`).
  - `test_paddle_lifecycle.py`: `test_completed_first_txn_grants_period_entitlement` (Payment `amount_minor=432, tax_minor=33, fee_minor=55, earnings_minor=344`; Subscription `active`, `provider_subscription_id` set; one Entitlement `source='subscription_invoice'`, `scope='platform'`, `valid_until == billing_period.ends_at`; no `Invoice` row), `test_completed_twice_is_idempotent` (one Payment, one Entitlement), `test_completed_txn_for_other_user_goes_to_review` (`maison_user` of another member → `fulfillment_status='review'`, no Entitlement, review job exists), `test_amount_mismatch_goes_to_review` (US subtotal `499`), `test_address_country_mismatch_holds_for_review` (US order, address `GB` → `review`), `test_renewal_creates_cycle_order_and_extends` (`origin='subscription_recurring'`: new `Order(kind='renewal', subscription=sub)`, second Entitlement from previous end, `paid_through` updated), `test_past_due_keeps_current_period_only` (status `past_due`, entitlement `valid_until` unchanged, no new grant), `test_canceled_keeps_earned_period` (status `cancelled`, entitlement untouched), `test_subscription_event_before_transaction_waits_then_applies` (`subscription.created` first → job result `awaiting_resolution` or no-op without grant; then `transaction.completed` → grant; then re-run the subscription job → status synced), `test_sandbox_fact_rejected_in_live_mode` (`PADDLE_ENV='live'` with a `test_only` order → `provider_mode_mismatch`).
- [ ] **Step 2: Run** `$TEST billing.test_paddle_checkout billing.test_paddle_lifecycle` → FAIL.
- [ ] **Step 3: Implement**; all writes under `select_for_update` in the existing lock order (order → payment → refund; subscription → mandate).
- [ ] **Step 4: Run** `$TEST billing` → PASS.
- [ ] **Step 5: Commit** `git commit -m "Billing: Paddle checkout, API-verified grants and subscription lifecycle"`

### Task 6: Paddle cancel, customer portal, refunds and chargebacks (Media/commerce)

**Files:**
- Modify: `billing/subscriptions.py` (`queue_intent` accepts Paddle; new `portal` view), `billing/subscription_worker.py` (Paddle cancel branch), `billing/refunds.py` (Paddle adjustment branch), `billing/services.py` (`request_refund`/`approve_refund` full-only rule for Paddle), `billing/urls.py` (`commerce/subscriptions/<uuid>/portal`)
- Test: `billing/test_paddle_cancel_refund.py`

**Interfaces:**
- Consumes Tasks 3 and 5.
- Produces `POST /api/v1/commerce/subscriptions/{id}/portal` → `{'url': str, 'expires': 'session'}`, `require_fresh`, `Cache-Control: private, no-store`; `DomainError('portal_unavailable', 409)` for non-Paddle subscriptions.
- Paddle cancel job: payload `provider='paddle'`, `provider_mode=env`; result `{'subscription_id', 'status', 'cycle_end_request_accepted', 'provider_status'}`; Paddle 4xx for the 30-minute window → `awaiting_resolution` with `confirmation_poll_seconds=1800`.
- Paddle refund: `approve_refund` raises `refund_amount_must_be_full` (422) unless `amount_minor == payment.amount_minor`; worker maps adjustment `pending_approval→pending`, `approved→processed`, `rejected→failed`.

- [ ] **Step 1: Write failing tests:** `test_cancel_two_step_records_intent_then_calls_paddle_once` (API cancel → `cancel_at_period_end=True`; job run → `cancel_subscription` called once with the sub id; rerun after unknown outcome → not called again, `awaiting_resolution`), `test_cancel_inside_renewal_window_waits` (provider 422 fixture → blocked/pending with 1800 s poll, intent kept), `test_cancel_never_shortens_paid_period` (entitlement `valid_until` unchanged), `test_portal_requires_fresh_session_and_is_not_cached` (stale → `reauthentication_required`; fresh → url from fixture, `no-store`), `test_portal_refuses_other_members_subscription` (404), `test_partial_paddle_refund_refused`, `test_full_refund_creates_one_adjustment_and_revokes_on_approval` (`create_refund` once; adjustment `pending_approval` → refund `pending`; `approved` → `processed`, entitlement revoked, period-end cancel queued), `test_chargeback_adjustment_revokes_and_reviews` (`adjustment.created` with `action='chargeback'` → entitlement revoked, order `review`), `test_rejected_adjustment_keeps_access`.
- [ ] **Step 2: Run** `$TEST billing.test_paddle_cancel_refund` → FAIL.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** `$TEST billing` → PASS.
- [ ] **Step 5: Commit** `git commit -m "Billing: Paddle period-end cancel, portal link, full refunds and chargebacks"`

### Task 7: Razorpay India sandbox qualification command (Media/commerce + Root)

**Files:**
- Create: `billing/qualification.py` (shared evidence writer), `billing/management/commands/qualify_razorpay_sandbox.py`
- Test: `billing/test_qualify_razorpay.py`

**Interfaces:**
- Produces `billing.qualification.Evidence(path: Path, provider: str)` with `step(name: str, status: Literal['passed','failed','needs_owner','not_observed'], **facts) -> None` and `write() -> dict` (JSON with `generated_at`, `git_sha`, `provider`, `mode`, `steps`, buyer as `buyer_sha256`; refuses to write any key named `*secret*`, `*key*`, `*token*` or an `@` in values → `EvidenceUnsafe`).
- Command: `qualify_razorpay_sandbox --buyer <qualifier email> --unit month|year --approver <staff email> --evidence docs/evidence/razorpay-sandbox-pass-<YYYYMMDD>.json [--wait-seconds 900]`. Steps: `preflight` (mode test, enabled, webhook secret present, buyer in qualifiers, founding test offer active) → `order_created` (prints `/en/checkout/<order_id>/`) → `buyer_paid` (`needs_owner` until a captured Payment with `verification_source='razorpay_api_test'` appears, polling every 10 s) → `webhook_received` (PaymentEvent applied) → `entitlement_platform` → `sandbox_invoice` → `refund_processed` (staff approval via service, worker run, Razorpay test refund) → `entitlement_revoked` → `live_refused` (calls `configuration()` under `override_settings(RAZORPAY_MODE='live')` expecting `provider_not_enabled`).

- [ ] **Step 1: Write failing tests** (all provider calls patched; no network): `test_preflight_fails_closed_without_webhook_secret` (evidence step `preflight=failed`, exit code 1, no order), `test_full_run_with_mocked_provider_writes_all_steps_passed`, `test_timeout_marks_needs_owner_not_failed_success` (no capture within `--wait-seconds 1` → `buyer_paid=needs_owner`, later steps `not_observed`), `test_evidence_refuses_secret_like_keys`, `test_buyer_must_be_qualifier`.
- [ ] **Step 2: Run** `$TEST billing.test_qualify_razorpay` → FAIL.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** `$TEST billing` → PASS.
- [ ] **Step 5: Commit** `git commit -m "Billing: attended Razorpay test-mode Pass qualification with evidence"`
- [ ] **Step 6 (attended, after owner tasks OT2 and OT3):** deploy, set `RAZORPAY_ENABLED=true` (test mode) and `MAISON_SANDBOX_QUALIFIERS` on Render, run the command as a Render one-off job, buyer pays with a Razorpay test method, then unset both variables. Root commits the evidence file: `git commit -m "Evidence: Razorpay test-mode India Pass journey"`.

### Task 8: Paddle sandbox qualification command (Media/commerce + Root)

**Files:**
- Create: `billing/management/commands/qualify_paddle_sandbox.py`
- Modify: `billing/fixtures/paddle/*.json` (replace synthetic fixtures with redacted sandbox captures: ids kept, emails/names/addresses replaced with `example.test` values)
- Test: `billing/test_qualify_paddle.py`

**Interfaces:**
- Consumes `Evidence` (Task 7), Tasks 2–6.
- Command: `qualify_paddle_sandbox --market US|GB --buyer <qualifier email> --unit month|year --approver <staff email> --evidence docs/evidence/paddle-sandbox-<market>-<YYYYMMDD>.json [--wait-seconds 900]`. Steps: `preflight` (sandbox env, enabled, secrets, price ids, `verify_price` passes for both units) → `order_created` → `buyer_paid` (`needs_owner` until Payment `paddle_api_sandbox`) → `webhook_verified` (PaymentEvent applied for `transaction.completed`) → `tax_recorded` (facts `tax_minor`, `fee_minor`, `earnings_minor`, `identity_holds` = `tax+fee+earnings==amount`) → `subscription_active` → `entitlement_to_period_end` → `portal_link` (session created; URL not stored) → `cancel_scheduled` (two-click cancel through the API as the buyer; `scheduled_change.action=='cancel'`) → `refund_processed` (full adjustment approved in sandbox) → `entitlement_revoked` → `renewal` (`not_observed`) → `live_refused`.

- [ ] **Step 1: Write failing tests:** `test_preflight_refuses_live_env`, `test_full_run_with_mocked_paddle_passes`, `test_identity_failure_is_recorded_failed` (fixture earnings off by 1 → `tax_recorded=failed` and the run exits non-zero), `test_renewal_always_not_observed`.
- [ ] **Step 2: Run** `$TEST billing.test_qualify_paddle` → FAIL.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** `$TEST billing` → PASS.
- [ ] **Step 5: Commit** `git commit -m "Billing: attended Paddle sandbox Pass qualification with evidence"`
- [ ] **Step 6 (attended, after OT1 and OT3):** set Paddle sandbox variables via the credential form/Render, run for US then GB, collect CSP reports from the browser console, update `content_security_policy` if Paddle.js needs another host (Task 3 test extended), unset `MAISON_SANDBOX_QUALIFIERS` and `PADDLE_ENABLED`. If `identity_holds` is false, stop and revise the Task 1 constraint before any release. Root commits evidence: `git commit -m "Evidence: Paddle sandbox US and GB Pass journeys"`.

### Task 9: Pass page and account page per market (Frontend)

**Files:**
- Modify: `web/views.py` (`pass_page` market context), `templates/web/pass.html`, `templates/web/includes/founding_offer.html`, Create: `templates/web/includes/market_offer.html`, `templates/web/includes/residence_form.html`
- Modify: `client/commerce.tsx` (Paddle.js loader and overlay), `client/commerce-state.ts` (`validCheckout` accepts the Paddle shape), `client/billing-history.tsx` (provider-aware rows, "Manage payment method"), `web/i18n.py`
- Test: `web/test_pass_markets.py`, `client/state.test.ts` (commerce state cases)

**Interfaces:**
- Consumes `resolve_market`, `market_plans_open`, `market_prices`, `founding_plans_open`, `founding_prices`, `purchase_gate`, `checkout_data` Paddle shape, `/me/billing-residence`, `/commerce/subscriptions/{id}/portal`.
- `pass_page` context adds `market: str | None`, `market_state: 'free'|'declare'|'edge_mismatch'|'no_paid_plan'|'open'|'closed'`, `market_prices: dict[str,str]` (display strings, e.g. `{'month':'3.99','year':'39'}`), `qualifier: bool`.
- i18n keys (EN and BN): `residence_question`, `residence_option_IN|US|GB`, `residence_edge_rule`, `residence_mismatch`, `no_paid_plan_here`, `pass_in_prepaid` ("INR {month} for a month or INR {year} for a year. Paid once; it does not renew."), `pass_us_price` ("USD {month}/month or USD {year}/year, plus applicable sales tax calculated at checkout."), `pass_gb_price` ("GBP {month}/month or GBP {year}/year, VAT included."), `pass_renews` ("Renews automatically until you cancel; cancel any time in Settings, and access lasts to the end of the paid period."), `paddle_seller` ("Sold by Paddle.com, our reseller and merchant of record."), `price_lock` ("Your price stays the same for as long as you stay a member."), `manage_payment_method`.

- [ ] **Step 1: Write failing tests** in `web/test_pass_markets.py`: `test_free_access_page_unchanged_for_us_member` (free access on, US residence → no `USD`, no `pass_us_price` text, existing free copy present), `test_undeclared_member_sees_residence_question_without_preselection` (three radios, none `checked`), `test_edge_mismatch_shows_rule_and_no_price`, `test_brazil_member_sees_no_paid_plan` (and for SG, MY, ID, PH, TH), `test_us_open_shows_usd_tax_and_seller_lines` (`USD 3.99/month or USD 39/year, plus applicable sales tax`, `Sold by Paddle.com`, `Renews automatically`), `test_gb_open_shows_vat_included` (`GBP 3.49/month or GBP 34/year, VAT included`), `test_in_open_shows_prepaid_not_renewing` (`Paid once; it does not renew.`), `test_prices_come_from_offers_not_copy` (no digit in any of the new i18n strings), `test_no_countdown_or_prechecked_input` (`checked` and `countdown` absent from the page), `test_bengali_strings_exist_for_new_keys`. In `client/state.test.ts`: `validCheckout` true for `{provider:'paddle',environment:'sandbox',client_token:'test_x',transaction_id:'txn_…'}`, false for a Paddle shape with a mismatched amount currency.
- [ ] **Step 2: Run** `$TEST web.test_pass_markets` and `npm test` → FAIL.
- [ ] **Step 3: Implement.** Paddle.js loads from `https://cdn.paddle.com/paddle/v2/paddle.js` only when `checkout.provider=='paddle'`; sandbox sets the sandbox environment before initializing with the client token; `checkout.completed` → `POST /commerce/orders/{id}/verify` then the existing order poll. Account page: Paddle subscription row shows "Cancel" (existing two-step review, D9) and "Manage payment method" (fresh session; opens the returned URL in the same tab); India prepaid order shows paid-through and no cancel.
- [ ] **Step 4: Run** `$TEST web` and `npm test && npm run build` → PASS; ui-consistency verifying pass and a browser check of the three market states at 390 px and 1280 px (screenshots under `docs/evidence/pass-markets-<date>/`).
- [ ] **Step 5: Commit** `git commit -m "Web: Pass and account pages per market with Paddle overlay checkout"`

### Task 10: Notices, terms and per-currency revenue (Root + Media/commerce)

**Files:**
- Modify: `contracts/territory-notices.json` (add `version` to every row; US/GB Paddle paragraphs; IN Razorpay paragraph), `config/territories.py` (`validate_territory_notices` requires `version`), `config/settings.py` (`PRIVACY_NOTICE_VERSION='earnalism-privacy-2026-11-28-v2'`) (Root)
- Modify: `web/legal.py` (providers section names Paddle for US/GB and Razorpay for IN purchases; paid-plan terms only when free access is off) (Frontend lane; Root sends the copy)
- Modify: `billing/revenue.py`, `billing/revenue_models.py` (Media/commerce); `operations/management/commands/revenue_report.py` prints one block per currency (Root)
- Test: `web/test_territory_notices.py` (extend), `billing/test_revenue.py` (extend)

**Interfaces:**
- `validate_territory_notices(rows, service_territories)` raises `ImproperlyConfigured` when a row lacks a non-empty `version`.
- `month_report(month) -> dict` returns `{'month', 'by_currency': {cur: {'by_source': {...}, 'pass_basis': 'invoiced'|'paddle_earnings', 'total_minor': int, 'set_aside_due_minor': int}}, 'spends', 'overdue_paybacks'}`; `record_set_aside(month, amount_minor, currency='INR', update=False)`; `record_spend(month, amount_minor, purpose, approved_by, payback_due, currency='INR')` checks totals within that currency only.

- [ ] **Step 1: Write failing tests:** notices — `test_row_without_version_refuses_startup`, `test_us_and_gb_privacy_names_paddle_as_merchant_of_record`, `test_in_privacy_names_razorpay_for_purchases`, `test_privacy_version_bumped` (`Consent.necessary_notice_version` of a new signup == `'earnalism-privacy-2026-11-28-v2'`); revenue — `test_paddle_pass_revenue_is_earnings_not_gross` (payment amount 432/tax 33/fee 55/earnings 344, `payout_earnings_minor=344`, `payout_currency='USD'` → `by_currency['USD']['by_source']['pass']==344`), `test_sandbox_payments_are_never_revenue`, `test_india_prepaid_pass_counted_from_invoices` (non-test IN Pass order invoice 9900 → INR pass 9900), `test_set_aside_is_thirty_percent_per_currency` (INR 9900 → 2970; USD 344 → 103), `test_spend_limited_to_same_currency_set_aside` (USD set-aside 103; INR spend 100 with no INR set-aside → `SPEND_EXCEEDS_SET_ASIDE`), `test_refunded_paddle_payment_deducts_its_earnings`.
- [ ] **Step 2: Run** `$TEST web.test_territory_notices billing.test_revenue` → FAIL.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** `$TEST web billing operations` → PASS.
- [ ] **Step 5: Commit** `git commit -m "Notices and revenue: Paddle and Razorpay recipients, per-currency Pass revenue and set-aside"`

### Task 11: Contracts, records and owner list (Root)

**Files:**
- Modify: `contracts/openapi.yaml` (`/webhooks/paddle`, `/me/billing-residence`, `/commerce/subscriptions/{id}/portal`, `Order.checkout` one-of Razorpay|Paddle, `Offer.market`, `Subscription.provider`), `contracts/database-model.md` and `contracts/database.sql` (new columns, constraints, triggers), `contracts/runtime-config.json` (Paddle variables, defaults off)
- Modify: `docs/APPROVED_BASELINE.md` (owner-approved amendment 28 Nov 2026: Paddle merchant of record for US/GB only), `docs/OWNER_TASKS.md` (OT1–OT7), `plans/pending/earnalism-revenue-growth.md` (Progress: 3.4, 3.5, Phase 9), `docs/superpowers/plans/2026-11-25-earnalism-revenue-phases-5-9.md` (Task 15 points here), `docs/IMPLEMENTATION_STATUS.md`
- Test: `client/contracts.test.mjs` (extend), Create: `integration_tests/test_payment_contracts.py`

**Interfaces:**
- Consumes every earlier task's endpoint and schema names exactly as defined above.

- [ ] **Step 1: Write failing contract checks:** in `integration_tests/test_payment_contracts.py` (`test_payment_paths_in_openapi_and_urls`, `test_paddle_runtime_defaults_off`) assert that `POST /api/v1/webhooks/paddle`, `GET|PUT /api/v1/me/billing-residence` and `POST /api/v1/commerce/subscriptions/{subscription_id}/portal` must exist in `openapi.yaml` and in `billing/urls.py`/`accounts/urls.py`; `runtime-config.json` must list `PADDLE_ENABLED` with default `false`.
- [ ] **Step 2: Run** `$TEST integration_tests` and `node client/contracts.test.mjs` → FAIL.
- [ ] **Step 3: Update** the contracts and records; the baseline amendment quotes the owner's 28 Nov decision and states the scope (US/GB only, sandbox only, live by later owner instruction).
- [ ] **Step 4: Run** the full suite `$TEST accounts billing core library learning reader web operations integration_tests` and `npm test` → PASS; `.venv/bin/python manage.py check --deploy` with production-like env (Paddle and Razorpay disabled, free access on) → no errors.
- [ ] **Step 5: Commit** `git commit -m "Contracts and records: Paddle US/GB paying accounts (sandbox), owner tasks"`

## Owner actions this plan waits on

| Needed for | Action |
|---|---|
| Task 7 step 6 | OT2: Razorpay test mode switched on for the run (keys already on Render); OT3: qualifier approval and attended buyer |
| Task 8 step 6 | OT1: Paddle sandbox account, product and four prices, notification destination, credentials via the secure form; OT3 |
| Before Task 9 copy ships | O2: "Founding member" label for US/GB or not |
| Before India renewal work | O1: prepaid India Pass acceptable for now |
| Live (not in this plan) | OT4 Paddle seller verification and domain approval; OT5 Razorpay live approval and finance policy; OT6 free access off |

## Order of execution

Task 1 → 2 → 3 → 4 → 5 → 6 (each reviewed before the next). Task 7 after Task 4; Task 8 after Task 6; Task 9 after Tasks 5–6 (can start on the IN states after Task 4); Task 10 after Task 5; Task 11 last, plus each task's contract lines as they land. Attended steps 7.6 and 8.6 run after deploy with the owner's credentials.
