import assert from "node:assert/strict";
import test from "node:test";
import { CURRENCY_EXPONENT, formatMoney, majorAmount, offerCard, validCheckout, type Checkout } from "./commerce-state";

const amount = { amount_minor: 1200, currency: "SGD" };
const checkout: Checkout = {
  provider: "xendit",
  mode: "test",
  checkout_url: "https://checkout.xendit.co/web/5f9a3cbf2e1b8a0c7d4e6f01",
  amount,
};

test("Xendit checkout is valid only for the fixed hosted page, test mode and its own SG/PH/TH amount", () => {
  assert.equal(validCheckout(checkout, amount), true);
  assert.equal(validCheckout({ ...checkout, checkout_url: "https://checkout.xendit.co.evil.test/web/5f9a3cbf2e1b8a0c7d4e6f01" } as Checkout, amount), false);
  assert.equal(validCheckout({ ...checkout, checkout_url: "http://checkout.xendit.co/web/5f9a3cbf2e1b8a0c7d4e6f01" } as Checkout, amount), false);
  assert.equal(validCheckout({ ...checkout, checkout_url: "https://evil.test/https://checkout.xendit.co/web/5f9a3cbf2e1b8a0c7d4e6f01" } as Checkout, amount), false);
  assert.equal(validCheckout({ ...checkout, mode: "live" } as never, amount), false);
  assert.equal(validCheckout({ ...checkout, amount: { amount_minor: 1, currency: "SGD" } }, amount), false);
  assert.equal(validCheckout({ ...checkout, amount: { amount_minor: 1200, currency: "USD" } }, { amount_minor: 1200, currency: "USD" }), false);
  for (const currency of ["PHP", "THB"]) {
    const money = { amount_minor: 29900, currency };
    assert.equal(validCheckout({ ...checkout, amount: money }, money), true);
  }
});

test("minor units are scaled by the currency's own exponent and match Intl", () => {
  for (const [currency, exponent] of Object.entries(CURRENCY_EXPONENT)) {
    assert.equal(new Intl.NumberFormat("en", { style: "currency", currency }).resolvedOptions().maximumFractionDigits, exponent, currency);
  }
  assert.equal(majorAmount({ amount_minor: 1234, currency: "SGD" }), 12.34);
  assert.equal(majorAmount({ amount_minor: 29900, currency: "PHP" }), 299);
  assert.ok(Number.isNaN(majorAmount({ amount_minor: 1, currency: "JPY" })));
  assert.equal(formatMoney({ amount_minor: 1, currency: "JPY" }, "en"), "");
  assert.equal(formatMoney({ amount_minor: 1990, currency: "THB" }, "en", { currencyDisplay: "code" }).replace(/\s/g, " "), "THB 19.90");
  assert.equal(formatMoney({ amount_minor: 1200, currency: "SGD" }, "en", { currencyDisplay: "code" }).replace(/\s/g, " "), "SGD 12.00");
});

test("a Xendit Pass card is buyable only with its market's tax lines (no configuration, no card)", () => {
  const offer = { kind: "one_time_pass", auto_renews: false, price: amount };
  assert.deepEqual(offerCard(offer, undefined), { lines: [], buyable: false });
  assert.deepEqual(offerCard(offer, { USD: { tax: "t", lock: "l" } }), { lines: [], buyable: false });
  assert.deepEqual(offerCard(offer, { SGD: { tax: "The price includes GST at 9%.", lock: "l" } }), { lines: ["The price includes GST at 9%.", "l"], buyable: true });
});
