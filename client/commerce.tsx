import { useEffect, useRef, useState } from "react";
import { mountIsland } from "./lifecycle";
import { api, t, errorText, locale, readBootstrap } from "./api";
import {
  offerSnapshotKey,
  validCheckout,
  accessGranted,
  orderStatusKey,
  checkoutReturnPath,
  offerCard,
  type CardTerms,
  type Money,
  type Checkout,
  type PaddleCheckout,
  type XenditCheckout,
  formatMoney,
  type RazorpayCheckout,
} from "./commerce-state";
import { scriptLanguage } from "./state";
interface Offer {
  offer_id: string;
  version: number;
  name: string;
  availability: string;
  price: Money | null;
  terms_version: string;
  terms_summary: string;
  auto_renews?: boolean;
  kind?: string;
}
interface Order {
  order_id: string;
  status: string;
  fulfillment_status: string;
  amount: Money;
  checkout: Checkout | null;
  return_path?: string;
  expires_at?: string;
}
interface Callback {
  razorpay_order_id: string;
  razorpay_payment_id: string;
  razorpay_signature: string;
}
interface PaddleEvent {
  name?: string;
}
interface PaddleJS {
  Environment: { set: (environment: "sandbox") => void };
  Initialize: (options: { token: string; eventCallback: (event: PaddleEvent) => void }) => void;
  Checkout: { open: (options: { transactionId: string; settings: Record<string, string> }) => void };
}
interface Widget {
  open: () => void;
  on: (event: string, callback: () => void) => void;
}
declare global {
  interface Window {
    Razorpay?: new (options: Record<string, unknown>) => Widget;
    Paddle?: PaddleJS;
  }
}
const sdks = new Map<string, Promise<void>>();
/** Loads one provider script once (Razorpay for India, Paddle.js for US/GB) and only when its order needs it. */
function loadScript(src: string, ready: () => boolean) {
  let pending = sdks.get(src);
  if (pending) return pending;
  pending = new Promise<void>((resolve, reject) => {
    if (ready()) {
      resolve();
      return;
    }
    const script = document.createElement("script");
    script.src = src;
    const fail = () => {
      clearTimeout(timeout);
      script.remove();
      sdks.delete(src);
      reject(new Error("checkout_unavailable"));
    };
    const timeout = setTimeout(fail, 15000);
    script.onload = () => {
      clearTimeout(timeout);
      if (ready()) resolve();
      else fail();
    };
    script.onerror = fail;
    document.head.append(script);
  });
  sdks.set(src, pending);
  return pending;
}
const loadSDK = () => loadScript("https://checkout.razorpay.com/v1/checkout.js", () => !!window.Razorpay);
// Paddle.js v2 (https://developer.paddle.com/paddle-js/include-paddlejs). Initialize runs once per page; the current
// order's handler is swapped in through `paddleEvents`.
let paddleEvents: (event: PaddleEvent) => void = () => {};
let paddleToken = "";
async function openPaddle(checkout: PaddleCheckout, onEvent: (event: PaddleEvent) => void) {
  await loadScript("https://cdn.paddle.com/paddle/v2/paddle.js", () => !!window.Paddle);
  const paddle = window.Paddle!;
  paddleEvents = onEvent;
  if (!paddleToken) {
    if (checkout.environment === "sandbox") paddle.Environment.set("sandbox");
    paddle.Initialize({ token: checkout.client_token, eventCallback: (event) => paddleEvents(event) });
    paddleToken = checkout.client_token;
  } else if (paddleToken !== checkout.client_token) throw new Error("checkout_unavailable");
  // The Maison interface is English-only (owner decision), so the overlay opens in English on every page.
  paddle.Checkout.open({ transactionId: checkout.transaction_id, settings: { displayMode: "overlay", locale: "en" } });
}
/** Billing residence (spec 3.1): an explicit choice, nothing pre-selected; the server checks it against the edge country. */
function residenceForm(version: number, notice: string) {
  const form = document.getElementById("residence-form");
  const status = document.getElementById("residence-status");
  if (!(form instanceof HTMLFormElement) || !status || form.dataset.enhanced) return;
  form.dataset.enhanced = "true";
  const button = form.querySelector("button[type=submit]");
  form.addEventListener("submit", (event) => {
    event.preventDefault();
    const country = new FormData(form).get("country");
    if (typeof country !== "string" || !/^[A-Z]{2}$/.test(country)) {
      status.textContent = t("residence_choose");
      form.querySelector<HTMLInputElement>("input[name=country]")?.focus();
      return;
    }
    if (button instanceof HTMLButtonElement) button.disabled = true;
    status.textContent = "";
    void api("/me/billing-residence", { method: "PUT", version, body: { country, notice_version: notice } })
      .then(() => window.location.reload())
      .catch((error) => {
        status.textContent = errorText(error);
        if (button instanceof HTMLButtonElement) button.disabled = false;
      });
  });
}
function Commerce() {
  const bootstrap = readBootstrap<{order_id?: string; return_path?: string; free_access?: boolean; market_state?: string; subscription_running?: boolean; list_offers?: boolean; offer_terms?: Record<string, CardTerms>}>("commerce-bootstrap");
  const checkoutPage = !!bootstrap.order_id;
  const freeAccess = bootstrap.free_access === true;
  const [online, setOnline] = useState(navigator.onLine);
  const authenticated = !!document.body.dataset.memberId;
  const [offers, setOffers] = useState<Offer[] | undefined>(),
    [status, setStatus] = useState(""),
    [order, setOrder] = useState<Order>(),
    [busy, setBusy] = useState(false),
    [pollEpoch, setPollEpoch] = useState(0);
  // Offers are listed only where the page shows a market (open, or closed with its notice); never beside the
  // residence question, a mismatch or a country without a paid plan.
  // The server decides: an open market, or a closed one where an offer can still be bought (every card then carries
  // its market's lines). Never beside the residence question, a mismatch or a country without a paid plan.
  const listOffers = (bootstrap.list_offers ?? !bootstrap.market_state) && bootstrap.subscription_running !== true;
  const pendingOrderKey =
    "maison.checkout.order:" + (document.body.dataset.memberId || "guest");
  const keys = useRef(new Map<string, string>()),
    active = useRef(true);
  useEffect(() => {
    const update = () => setOnline(navigator.onLine);
    window.addEventListener("online", update);
    window.addEventListener("offline", update);
    return () => { window.removeEventListener("online", update); window.removeEventListener("offline", update); };
  }, []);
  useEffect(() => {
    active.current = true;
    try {
      const pending = bootstrap.order_id || sessionStorage.getItem(pendingOrderKey);
      if (pending && /^[a-f0-9-]{36}$/i.test(pending)) {
        setBusy(true);
        void api<Order>("/commerce/orders/" + pending)
          .then((value) => {
            if (active.current) setOrder(value);
            // Back from Xendit's hosted page: only queue the server's own reading of the invoice (it grants, this does not).
            if (value.checkout?.provider === "xendit" && !accessGranted(value) && new URLSearchParams(window.location.search).get("xendit_return") === "1")
              void api<Order>(`/commerce/orders/${value.order_id}/verify`, { method: "POST", key: crypto.randomUUID(), body: {} })
                .then((result) => { if (active.current) { setOrder(result); setPollEpoch((n) => n + 1); } })
                .catch((error) => { if (active.current) setStatus(errorText(error)); });
          })
          .catch((error) => {
            if (
              error instanceof Error &&
              "status" in error &&
              [403, 404].includes(Number(error.status))
            )
              sessionStorage.removeItem(pendingOrderKey);
            if (active.current) setStatus(errorText(error));
          })
          .finally(() => {
            if (active.current) setBusy(false);
          });
      }
    } catch {}

    if (authenticated && !checkoutPage && !freeAccess && listOffers) api<{ items: Offer[] }>("/commerce/offers")
      .then((data) => {
        if (active.current) setOffers(data.items);
      })
      .catch((error) => {
        if (active.current) {
          setOffers([]);
          setStatus(errorText(error));
        }
      });
    return () => {
      active.current = false;
    };
  }, []);
  useEffect(() => {
    if (
      !order ||
      !["creating", "created", "pending", "paid"].includes(order.status) ||
      accessGranted(order)
    )
      return;
    let cancelled = false,
      attempts = 0;
    const timer = setInterval(() => {
      if (++attempts >= 20) clearInterval(timer);
      if (!navigator.onLine) return;
      void api<Order>("/commerce/orders/" + order.order_id)
        .then((value) => {
          if (!cancelled) setOrder(value);
        })
        .catch((error) => {
          if (!cancelled) setStatus(errorText(error));
        });
    }, 3000);
    return () => {
      cancelled = true;
      clearInterval(timer);
    };
  }, [order?.order_id, order?.status, order?.fulfillment_status, pollEpoch]);
  async function create(offer: Offer) {
    if (freeAccess) return;
    setBusy(true);
    try {
      const snapshot = offerSnapshotKey(offer);
      const storageKey =
        "maison.checkout.retry:" +
        (document.body.dataset.memberId || "guest") +
        ":" +
        snapshot;
      let stored: string | null = null;
      try {
        stored = sessionStorage.getItem(storageKey);
      } catch {}
      const key = keys.current.get(snapshot) || stored || crypto.randomUUID();
      try { sessionStorage.setItem(storageKey, key); } catch {}
      keys.current.set(snapshot, key);
      const result = await api<Order>("/commerce/orders", {
        method: "POST",
        key,
        body: {
          offer_id: offer.offer_id,
          offer_version: offer.version,
          terms_version: offer.terms_version,
          return_path: checkoutReturnPath(bootstrap.return_path,locale),
        },
      });
      setOrder(result);
      try { sessionStorage.setItem(pendingOrderKey, result.order_id); sessionStorage.removeItem(storageKey); } catch {}
      keys.current.delete(snapshot);
      setStatus("");
      window.location.assign(`/${locale}/checkout/${result.order_id}/`);
    } catch (error) {
      setStatus(errorText(error));
    } finally {
      setBusy(false);
    }
  }
  async function pay() {
    if (freeAccess || !online || !order || !validCheckout(order.checkout, order.amount)) return;
    setBusy(true);
    try {
      if (order.checkout.provider === "paddle") await payPaddle(order, order.checkout);
      else if (order.checkout.provider === "xendit") payXendit(order.checkout);
      else await payRazorpay(order, order.checkout);
    } catch (error) {
      setStatus(errorText(error));
      setBusy(false);
    }
  }
  /** Xendit's hosted page (fixed host, checked by validCheckout). Access is never granted on return: the server re-reads the invoice. */
  function payXendit(checkout: XenditCheckout) {
    setStatus(t("pass_payment_completed"));
    window.location.assign(checkout.checkout_url);
  }
  async function payPaddle(current: Order, checkout: PaddleCheckout) {
    let completed = false;
    await openPaddle(checkout, (event) => {
      if (!active.current) return;
      if (event.name === "checkout.completed" && !completed) {
        completed = true;
        setStatus(t("pass_payment_completed"));
        // Only queues the server's own reading of the transaction (C6); access waits for that verification.
        void api<Order>(`/commerce/orders/${current.order_id}/verify`, { method: "POST", key: crypto.randomUUID(), body: {} })
          .then((result) => { if (active.current) setOrder(result); })
          .catch((error) => { if (active.current) setStatus(errorText(error)); })
          .finally(() => { if (active.current) { setBusy(false); setPollEpoch((n) => n + 1); } });
      } else if (event.name === "checkout.closed" && !completed) {
        setStatus(t("payment_pending"));
        setBusy(false);
      } else if (event.name === "checkout.payment.failed" || event.name === "checkout.error") {
        setStatus(t("payment_not_completed"));
        if (event.name === "checkout.error") setBusy(false);
      }
    });
  }
  async function payRazorpay(current: Order, checkout: RazorpayCheckout) {
    await loadSDK();
    const widget = new window.Razorpay!({
      key: checkout.public_key_id,
      order_id: checkout.provider_order_id,
      amount: checkout.amount.amount_minor,
      currency: checkout.amount.currency,
      name: checkout.name,
      description: checkout.description,
      handler: (callback: Callback) => {
        void api<Order>(`/commerce/orders/${current.order_id}/verify`, {
          method: "POST",
          key: crypto.randomUUID(),
          body: callback,
        })
          .then((result) => {
            if (active.current) {
              setOrder(result);
              setStatus(
                accessGranted(result)
                  ? t("payment_confirmed")
                  : t(orderStatusKey(result)),
              );
            }
          })
          .catch((error) => setStatus(errorText(error)))
          .finally(() => { if (active.current) setBusy(false); });
      },
      modal: {
        ondismiss: () => {
          if (active.current) {setStatus(t("payment_pending"));setBusy(false);}
        },
      },
    });
    widget.on("payment.failed", () => {if (active.current) {setStatus(t("payment_not_completed"));setBusy(false);}});
    widget.open();
  }
  return (
    <section aria-busy={busy}>
      <p role="status" aria-live="polite">{status}</p>
      {!online ? <p className="notice">{t("purchase_online_only")}</p> : null}
      {!authenticated ? <div className="empty-state"><h2>{t("pass_guest_title")}</h2><p>{t("pass_guest_help")}</p><a className="button" href={`/${locale}/sign-in/?return_to=${encodeURIComponent(`/${locale}/pass/`)}`}>{t("sign_in")}</a></div> : null}
      {checkoutPage && !order && !busy ? <div className="empty-state"><p>{t("order_unavailable")}</p><button onClick={() => window.location.reload()}>{t("retry")}</button><a href={`/${locale}/pass/`}>{t(freeAccess?"back_to_free_access":"choose_another_offer")}</a></div> : null}
      {freeAccess || !authenticated || checkoutPage || !listOffers ? null : offers === undefined ? (
        <p>{t("loading")}</p>
      ) : !offers.length ? (
        <p>{t("no_offer")}</p>
      ) : (
        offers.map((offer) => {
          const card = offerCard(offer, bootstrap.offer_terms);
          return (
          <article className="offer-card" key={offer.offer_id}>
            <h2 lang={scriptLanguage(offer.name)}>{offer.name}</h2>
            <p lang={scriptLanguage(offer.terms_summary)}>{offer.terms_summary}</p>
            {offer.price ? (
              <p className="offer-price">
                {formatMoney(offer.price, locale, {
                  currencyDisplay: "code",
                  trailingZeroDisplay: "stripIfInteger",
                } as Intl.NumberFormatOptions)}
              </p>
            ) : null}
            {card.lines.length ? <p className="fine">{card.lines[0]} {card.lines[1]}</p> : null}
            <p className="fine">{t(offer.auto_renews ? "pass_renews" : "fixed_duration_notice")}</p>
            {card.lines[2] ? <p className="fine">{card.lines[2]}</p> : null}
            <button
              disabled={
                busy || !online ||
                !!order ||
                offer.availability !== "available" ||
                !offer.price ||
                !card.buyable
              }
              onClick={() => void create(offer)}
            >
              {t("continue_checkout")}
            </button>
          </article>
          );
        })
      )}
      {order ? (
        <section>
          <h2>{t("order_status")}</h2>
          <p role="status">{t(orderStatusKey(order))}</p>
          <p>{formatMoney(order.amount, locale)}</p>
          {accessGranted(order) ? <a className="button" href={checkoutReturnPath(order.return_path,locale)}>{t("return_to_content")}</a> : null}
          <p>
            {t("order_reference")}: {order.order_id}
          </p>
          {!freeAccess && validCheckout(order.checkout, order.amount) ? (
            <button disabled={busy || !online} onClick={() => void pay()}>
              {t("pay_securely")}
            </button>
          ) : null}
          <button
            disabled={busy || !online}
            onClick={() =>
              void api<Order>("/commerce/orders/" + order.order_id)
                .then(setOrder)
                .catch((error) => setStatus(errorText(error)))
            }
          >
            {t("refresh_status")}
          </button>
          {!freeAccess && !validCheckout(order.checkout, order.amount) && !accessGranted(order) && !["failed","cancelled","expired","refunded"].includes(order.status) ? <p className="fine">{t("checkout_provider_unavailable")}</p> : null}
          {accessGranted(order)||["failed","cancelled","expired","refunded"].includes(order.status)?<a href={`/${locale}/pass/`} onClick={()=>{try { sessionStorage.removeItem(pendingOrderKey); } catch {}}}>{t(freeAccess?"back_to_free_access":"choose_another_offer")}</a>:null}
        </section>
      ) : null}
    </section>
  );
}
export function mount() {
  const bootstrap = readBootstrap<{residence_version?: number; notice_version?: string}>("commerce-bootstrap");
  if (typeof bootstrap.notice_version === "string") residenceForm(Number(bootstrap.residence_version) || 0, bootstrap.notice_version);
  mountIsland(document.getElementById("commerce-island"), () => <Commerce />);
}
mount();
