# Pass and account pages per market, 29 Nov 2026 (Task 9 and fix round 1)

These are local screenshots, not production evidence:

- Server: Django on 127.0.0.1 against a scratch PostgreSQL database.
- Members: fictional `example.test` accounts, signed in through the real login API.
- Edge country: set by a local-only header middleware that was never committed.
- Offers: local rows, with no calls to any provider.
- Sizes: desktop 1280 px and mobile 390 px, deviceScaleFactor 1. No console errors or horizontal overflow were seen.
- Format: converted from PNG to JPEG (quality 82) for size. Full-page account screenshots are left out; only the
  billing section is kept.

| File | Shows |
| --- | --- |
| `pass-IN-*` | India: founding wording, prepaid line ("Paid once; it does not renew.") and sourced anchors |
| `pass-US-*`, `pass-GB-*` | US/GB: "Founding member" with the price lock (O2); each offer card carries its tax line, the price lock, the renewal sentence (shown once, on the card) and "Sold by Paddle.com" |
| `pass-declare-US-*` | Residence question: three radios, none selected, with the edge-country rule |
| `pass-US-subscribed-*` | A member whose subscription is running: told so instead of being offered a second one |
| `account-US-*-billing`, `account-GB-*-billing` | Paddle subscription row: status, paid-through, seller line, "Review cancellation" and "Manage payment method" |
| `account-IN-*-billing` | Billing section of an India member |
| `account-IN-*-prepaid-order` | India prepaid order: paid-through date, "Paid once; nothing renews, so there is nothing to cancel.", no cancel |

A local fixture does not certify Paddle, Razorpay, live merchant wording or a real device.
