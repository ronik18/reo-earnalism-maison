# Codex prompt: owner batch 2, 29 Nov 2026 (every waiting item a browser agent can do)

You are operating the owner's signed-in browser for the Earnalism project (GitHub repo ronik18/reo-earnalism-maison;
Modal workspace). Do the tasks in order. Each is independent: if one fails, report it and go on.

Rules:
- Spend nothing. Do not upgrade any plan or add any payment method.
- Approve, sign, post, publish, merge or delete nothing.
- Never copy, print or paste a secret value, token, password or code. Report names and yes/no only.
- If a page asks for a sign-in, a 2-step code or a payment, stop that task and report what it asks.

## Task 1: set the Modal spending limit to US$42.50 a month

1. Open https://modal.com and go to the workspace's Settings → Usage / Billing (spend limit).
2. Set the monthly workspace spending limit to **42.50 USD** and save. If the page offers no higher value, use the
   highest it allows and report that number.
3. On the same page, note the **month-to-date usage in USD** shown for the current month.

## Task 2: confirm the Modal keys the workflow needs (names only)

1. Open https://github.com/ronik18/reo-earnalism-maison/settings/secrets/actions
2. Report whether repository secrets named exactly `MODAL_TOKEN_ID` and `MODAL_TOKEN_SECRET` exist (yes/no each).
   Do not open, edit or reveal them. Do not create or delete any secret.

## Task 3: confirm the Modal workflow is healthy (read only)

1. Open https://github.com/ronik18/reo-earnalism-maison/actions/workflows/modal-jobs.yml
2. Report the date and result (success / failure / cancelled) of the 5 most recent runs, and the branch each ran on.
   Do not re-run, cancel or start anything.

## Task 4: check the YouTube connection (stop at any sign-in)

Open YouTube Studio for the Earnalism channel. Report whether it is signed in and which channel name shows. If a
sign-in or consent screen appears, stop and report what it asks; the owner completes sign-ins personally.

## Report back in exactly this form

```
Task 1 Modal limit
Limit set to: <USD> (or: could not set, because <reason>)
Month-to-date usage: <USD>

Task 2 GitHub secrets
MODAL_TOKEN_ID: yes / no
MODAL_TOKEN_SECRET: yes / no

Task 3 modal-jobs runs (newest first)
<date> | <result> | <branch>   (x5)

Task 4 YouTube
Status: <signed in as "<channel>" | needs the owner's sign-in: what it asks>

Anything unexpected: <text or "none">
```
