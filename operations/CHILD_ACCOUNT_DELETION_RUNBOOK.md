# Runbook: a parent asks us to delete a child's account

Owner instruction, 29 Nov 2026: "Do not collect any child's data anywhere." Earnalism accounts are for adults 18 or older in every territory, and there is no parent or guardian account route. If a child created an account anyway, a parent or legal guardian may write to sales@reoenterprise.org. This runbook is the procedure. It sits inside the general [privacy request runbook](../docs/PRIVACY_REQUEST_AND_INCIDENT_RUNBOOK.md): use that runbook's private case register, deadlines and closure rules.

## 1. Receive

- Record the receipt time (UTC) and an opaque case reference in the private case register.
- Do not paste the child's details into Git, chat, tickets or the command `--reason`.
- Ask only for the account's email address. Do not ask for the child's name, date of birth, an identity document, a password or an email link.

## 2. Check

- Find the account. If no active member account has that address, the command says so; reply that no such account was found, and do not reveal whether the address ever existed.
- Staff accounts are refused by the command and need a separate decision.
- The request is honoured without proof of parenthood: deleting a child's account only removes data. Do not disclose or export any of the account's data to the requester. An export to a parent is not available.
- Where reasonable, also write to the account's own email address to say that the account will be deleted at a parent's or guardian's request.

## 3. Preview, then delete

Run from the application environment, where management-shell access is the authorization boundary:

```sh
python manage.py delete_account --email "$ACCOUNT_EMAIL" --reason "$CASE_REFERENCE"
python manage.py delete_account --email "$ACCOUNT_EMAIL" --reason "$CASE_REFERENCE" --apply
```

The first command is a preview: it changes nothing and prints the account's public ID, whether it is guardian-managed and how many guardian records it has. The second runs the existing privacy-deletion path (`accounts.privacy.delete_account`), the same one a member's own deletion request uses. It:

- removes the name, email address, password, reading progress, notes, saved items and lists, learning progress, preferences, consents, linked Google identity and pending email links;
- signs every device out and revokes download licences;
- withdraws every parent or guardian permission record for the account and gives it a 7-day proof window, after which routine retention cleanup (`run_maintenance` / `cleanup_retention`) deletes it;
- records `privacy.operator_deletion` (the reason, the public account ID and a keyed digest of the email address, never the address itself) and `privacy.account_anonymised`.

If the command reports `privacy_hold` or `awaiting_resolution`, deletion is not complete. A recorded legal hold or an unresolved payment must be reviewed first. Do not remove hold markers to force completion. A `delivery_failed` result means private export cleanup will be retried by the maintenance worker; check that the job reaches `done`.

## 4. Close

- Reply to the parent or guardian that the account has been deleted, or say what is still pending and why.
- Do not include any of the child's data in the reply.
- Note that backup copies expire through the backup cycle in the privacy notice, and that business-mailbox copies of the request remain operator-managed.
- Record the outcome and the job ID in the private case register.

Parent or guardian deletion requests that were already queued in the app before 29 Nov 2026 still complete through the maintenance worker. Any other guardian route now returns `410 child_accounts_unavailable`.
