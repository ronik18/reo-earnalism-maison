# Decision: one login answer for "wrong password" and "not yet verified"

Date: 29 November 2026. Decided in the Earnalism security analysis session, under the owner's explicit instruction of the same day to make this decision on their behalf ("Take autonomous ... decision yourself as per the most optimized user experience"). This records an owner-approved departure from the reviewed API contract, as AGENTS.md requires for contract changes. Root Integration owns the contract and code changes below; nothing here has been applied.

## The problem

`POST /api/v1/auth/login` answers differently depending on whether the email has an account:

- a correct password on an unverified account gets 403 `email_verification_required` (`accounts/services.py:247`);
- anything else gets 403 `invalid_credentials`.

Anyone can register (or claim, through the guardian flow) any email with a password they choose. If the email is new, that creates an unverified account, and a login with the chosen password says "verify your email". If the email already belongs to someone, the same login says "invalid credentials". So registration plus one login reveals whether any email has an account. This undoes the uniform 202 answers that registration, password reset, magic link and guardian claim were built to give. It is the residual path behind findings F5 and F7, and it works without any guardian feature.

The contract asks for this split: `contracts/openapi.yaml`, `POST /api/v1/auth/login`, description: "known unverified valid credentials receive 403 email_verification_required".

## Decision

Login gives one answer whenever it does not sign the person in, whatever the reason.

1. **API.** Wrong password, unknown email, and correct password on an unverified account all return the same 403 problem: code `invalid_credentials`, the same status, body shape and headers. The response must not tell the two cases apart by code, detail, field or header.
2. **Wording, for the best experience a uniform answer allows.** The single message tells a genuine user both ways forward:
   > "We couldn't sign you in. Check your email and password. If you've just created your account, open the verification link we emailed you, or [send a new verification link]."

   The "send a new verification link" action calls the existing `POST /api/v1/auth/email-verifications/request`, which already answers 202 whether or not the account exists, so offering it to everyone leaks nothing.
3. **No silent side effects that differ.** A correct-password login on an unverified account must not automatically send a verification email or write anything a caller can see (rate-limit buckets the public endpoints read, audit rows exposed to users) that a wrong-password login would not. The user starts the resend themselves from the message.
4. **Same cost.** Both paths keep doing the full password check, so response time does not differ.
5. **Unchanged:** rate limits, the email-verification flow itself, and the rule that an unverified account cannot sign in.

## Why this choice

- It closes the enumeration path completely, for self-registration and for guardian claims, with one change in one place, instead of patching each flow that creates accounts.
- A real user who registered but has not verified loses almost nothing: the one message points them to the verification email and gives a one-click resend. That's the only person the old "verify your email" answer helped, and they get the same help.
- The other options were worse for users: hiding the verification hint entirely leaves genuine new users stuck, and sending an automatic email on login would open a different oracle and an email-spam path.

## Work for Root Integration (not done here)

- `contracts/openapi.yaml`, login description: replace the sentence about `email_verification_required` with "Generic credential error for every failed sign-in, including valid credentials on an unverified account."
- `accounts/services.py:247` (`login_member`): raise the same `DomainError('invalid_credentials', ...)` as the wrong-password branch instead of `email_verification_required`.
- `web/views.py:335` and `:344`: map the SSR sign-in failure to the one combined message above, with the resend action.
- Client (`client/auth.tsx`): show the same combined message and resend action for every failed sign-in.
- Tests: assert identical status, code, body and headers for wrong password vs correct-password-unverified, through both the API and the SSR form; update the tests that currently expect `email_verification_required` on login.
- Leave `accounts/google.py`'s own `email_verification_required` answers alone: those need a signed-in session or come from Google's verification of the identity, not from a password the caller chose.
