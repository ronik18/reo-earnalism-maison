# Codex prompt: owner batch, 29 Nov 2026 (every pending item a browser agent can do)

You are operating the owner's signed-in browser for the Earnalism (reo-earnalism-maison) project. Do the tasks below in
order. Each task is independent: if one fails, report it and go on to the next.

Ground rules:
- Spend nothing beyond what a task states.
- Approve, sign or accept nothing on the owner's behalf.
- Send no email or message.
- Never copy, paste or print any secret, password, code, signed link, or the contents of any file named `exchange.json`.
- Run every Colab notebook once only. If the browser crashes, recover and report; never press Run all a second time.

## Task 1: run the scene 14 shot 11 stills job (GPU; must finish before 30 Nov 2026 04:39 UTC)

1. Open https://colab.research.google.com/drive/1uh4WBTqVtqAaU0ByzFf_2HfTOJfKTXcG
   The notebook is in Drive folder `earnalism-audiovisual/bicharak/stills-f01s014-fix-r4/`. Do not touch `exchange.json`
   in that folder.
2. Go to Runtime → Change runtime type. Pick **A100 GPU** if it is offered, otherwise **L4 GPU**. Save.
3. Note the compute-units balance (Runtime → View resources).
4. In the first cell, change `RUN = False` to `RUN = True`. Change nothing else.
5. Run all, and allow the Drive mount for the owner's account if asked.
6. Wait for the last cell; it usually takes 10–20 minutes. If a cell stops on purpose, copy its message exactly. If a
   cell errors, copy the last 30 lines of its output.
7. Go to Runtime → Disconnect and delete runtime. Note the balance again.

## Task 2: check, without replying, for two awaited replies in the owner's business inbox

Search the business mailbox for replies received since 21 Nov 2026 from:
- **Yandex**, about entity or payment eligibility and a quote;
- the **Saudi** authority or partner, about cross-border and title applicability.

For each, report only whether a reply has arrived, the date and a one-line summary of what it asks or decides. Do not
reply, forward, label or delete anything. Do not open attachments.

## Task 3: report, without changing anything, whether the YouTube channel is connected

Open the place where the Earnalism YouTube sign-in was started. If YouTube or Google asks for a sign-in or a consent
screen, **stop and report what it asks**. That sign-in is for the owner to complete personally. Do not enter any password
or code.

## Report back in exactly this form

```
Task 1 stills-f01s014-fix-r4
Runtime: <A100 or L4>
Balance before: <n>   Balance after: <n>
Finished: yes / no
Last cell output (last 30 lines): <paste>

Task 2 inbox
Yandex reply: <none | date + one line>
Saudi reply: <none | date + one line>

Task 3 YouTube
Status: <connected | needs the owner's sign-in: what it asks>

Anything unexpected: <text or "none">
```
