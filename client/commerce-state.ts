import { validReturnPath } from "./state";
export interface Money {
  amount_minor: number;
  currency: string;
}
export interface RazorpayCheckout {
  provider: "razorpay";
  public_key_id: string;
  provider_order_id: string;
  amount: Money;
  name: string;
  description: string;
}
/** Paddle overlay checkout (US/GB): what Paddle.js needs to open the transaction the server created. */
export interface PaddleCheckout {
  provider: "paddle";
  environment: "sandbox" | "production";
  client_token: string;
  transaction_id: string;
  amount: Money;
}
/** Xendit hosted invoice (SG/PH/TH, sandbox only): the browser is sent to Xendit's fixed checkout host; nothing else. */
export interface XenditCheckout {
  provider: "xendit";
  mode: "test";
  checkout_url: string;
  amount: Money;
}
export type Checkout = RazorpayCheckout | PaddleCheckout | XenditCheckout;
/** Minor-unit exponent of each market currency (ISO 4217; all two decimals today). Unknown currencies fail closed. */
export const CURRENCY_EXPONENT: Record<string, number> = { INR: 2, USD: 2, GBP: 2, SGD: 2, PHP: 2, THB: 2 };
/** Major-unit amount of a minor-unit Money; NaN for an unknown currency so nothing is ever shown with a wrong scale. */
export function majorAmount(money: Money): number {
  const exponent = CURRENCY_EXPONENT[money.currency];
  return exponent === undefined ? NaN : money.amount_minor / 10 ** exponent;
}
/** Currency-formatted price/amount through Intl, scaled by the currency's own exponent (never a hard-coded /100). */
export function formatMoney(money: Money, locale: string, options: Intl.NumberFormatOptions = {}): string {
  const value = majorAmount(money);
  if (Number.isNaN(value)) return "";
  return new Intl.NumberFormat(locale, { style: "currency", currency: money.currency, ...options }).format(value);
}
const XENDIT_URL = /^https:\/\/checkout\.xendit\.co\/web\/[A-Za-z0-9_-]{8,64}$/;
// Paddle client-side tokens: test_ (sandbox) and live_ (production); transaction ids txn_ + 26 lowercase characters.
const PADDLE_TOKEN = { sandbox: /^test_[A-Za-z0-9]+$/, production: /^live_[A-Za-z0-9]+$/ } as const;
function sameAmount(checkout: { amount?: Money }, amount: Money): boolean {
  return (
    !!checkout.amount &&
    Number.isSafeInteger(amount.amount_minor) &&
    amount.amount_minor > 0 &&
    checkout.amount.amount_minor === amount.amount_minor &&
    checkout.amount.currency === amount.currency
  );
}
export function validCheckout(
  checkout: Checkout | null | undefined,
  amount: Money,
): checkout is Checkout {
  if (!checkout || !sameAmount(checkout, amount)) return false;
  if (checkout.provider === "razorpay")
    return (
      /^rzp_(test|live)_[A-Za-z0-9]+$/.test(checkout.public_key_id) &&
      /^order_[A-Za-z0-9]+$/.test(checkout.provider_order_id)
    );
  if (checkout.provider === "paddle")
    return (
      (checkout.environment === "sandbox" || checkout.environment === "production") &&
      PADDLE_TOKEN[checkout.environment].test(checkout.client_token) &&
      /^txn_[a-z0-9]{26}$/.test(checkout.transaction_id) &&
      ["USD", "GBP"].includes(checkout.amount.currency)
    );
  if (checkout.provider === "xendit")
    return (
      checkout.mode === "test" &&
      XENDIT_URL.test(checkout.checkout_url) &&
      ["SGD", "PHP", "THB"].includes(checkout.amount.currency)
    );
  return false;
}
export function accessGranted(order: {
  status: string;
  fulfillment_status: string;
}): boolean {
  return order.status === "paid" && order.fulfillment_status === "granted";
}

export function offerSnapshotKey(offer: {
  offer_id: string;
  version: number;
  terms_version: string;
}): string {
  return JSON.stringify([offer.offer_id, offer.version, offer.terms_version]);
}

export function orderStatusKey(order: {status:string;fulfillment_status:string}): string {
  if (accessGranted(order)) return "payment_confirmed";
  if (order.fulfillment_status === "refund_pending") return "payment_refund_pending";
  if (order.fulfillment_status === "refunded" || order.status === "refunded") return "order_refunded";
  if (order.status === "paid") return "payment_access_pending";
  return ["failed", "cancelled", "expired"].includes(order.status) ? "order_" + order.status : "payment_pending";
}

export function checkoutReturnPath(value: string | undefined, locale="en"):string {
  if (!value) return "/en/vault/";
  const path=validReturnPath(value,locale);
  return /^\/(en|bn)\/(checkout|sign-in|sign-up|sign-out|password-reset)(\/|\?|$)/.test(path) || path==="/en/" ? "/en/vault/" : path;
}

/** The lines a Pass card must carry, server-rendered per currency (its market): tax, price lock, seller (Paddle). */
export interface CardTerms {
  tax: string;
  lock: string;
  seller?: string;
}
const PASS_KINDS = ["one_time_pass", "pass_subscription"];
/**
 * What one offer card shows and whether it may offer checkout. A Pass card is buyable only with its market's lines,
 * and an auto-renewing card only with the merchant-of-record (seller) line too; anything else fails closed.
 */
export function offerCard(
  offer: { kind?: string; auto_renews?: boolean; price: Money | null },
  terms: Record<string, CardTerms> | undefined,
): { lines: string[]; buyable: boolean } {
  const pass = PASS_KINDS.includes(offer.kind || "") || offer.auto_renews === true;
  if (!pass) return { lines: [], buyable: true };
  const market = offer.price ? terms?.[offer.price.currency] : undefined;
  if (!market || !market.tax || !market.lock) return { lines: [], buyable: false };
  if (offer.auto_renews && !market.seller) return { lines: [], buyable: false };
  return { lines: [market.tax, market.lock, ...(market.seller ? [market.seller] : [])], buyable: true };
}
