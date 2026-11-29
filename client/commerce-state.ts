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
export type Checkout = RazorpayCheckout | PaddleCheckout;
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
