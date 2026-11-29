# Runbook: a parent asks us to delete a child's account

Owner instruction, 29 Nov 2026: "Do not collect any child's data anywhere." Earnalism accounts are for adults 18 or older in every territory, and there is no parent or guardian account route. If a child created an account anyway, a parent or legal guardian may write to sales@reoenterprise.org. This runbook is the procedure. It sits inside the general [privacy request runbook](../docs/PRIVACY_REQUEST_AND_INCIDENT_RUNBOOK.md): use that runbook's private case register, deadlines and closure rules.

**Never delete an account only because someone names its email address.** Verification depends on how the account was created (step 2).

## 1. Receive

- Record the receipt time (UTC), the address the request came from and an opaque case reference in the private case register.
- Do not paste the child's details into Git, chat, tickets or the command `--reason`.
- Ask only for the account's email address. Do not ask for the child's name, date of birth, an identity document, a password or an email link.

## 2. Preview and choose the verification route

Run from the application environment, where management-shell access is the authorization boundary. Email addresses are read from files or stdin, never from the command line, so they stay out of the process list and shell history. Put each address on the first line of a private temporary file outside the repository, and delete the files afterwards.

```sh
python manage.py delete_account --email-file "$ACCOUNT_EMAIL_FILE" --requester-email-file "$REQUESTER_EMAIL_FILE" --reason "$CASE_REFERENCE"
```

The preview changes nothing. It prints:

- `account`: the account's public ID;
- `guardian_managed`;
- the number of guardian records;
- `requester_is_recorded_guardian`.

Then follow one of these routes:

- **A. `guardian_managed: true`.** A parent or guardian created the account through the former parent route, before 29 Nov 2026, and the parent or guardian is on record.
  - Delete only if `requester_is_recorded_guardian` is `true`. That proves only that the address you typed is a recorded guardian's address. It does not prove the message came from that mailbox.
  - So before `--apply`, check that the message really came from that mailbox:
    - the visible `From` address matches the recorded address exactly;
    - in the full headers, the receiving server's `Authentication-Results` shows `dmarc=pass`, or SPF and DKIM pass, aligned to the sender's domain;
    - `Reply-To` does not point elsewhere.
  - If the headers do not pass, or anything looks forwarded or spoofed, write a new message, not a reply, to the recorded address. Ask the guardian to confirm the request from that mailbox, then use the confirming message instead. Record the header check in the private case register.
  - If it is `false`, reply to the requester asking them to write from the address they used for the parent route. Delete nothing.
- **B. `guardian_managed: false`.** The account was created with its own 18-or-older declaration, so only proof from its own mailbox can authorize deletion. The command refuses these accounts.
  - Reply that the parent or guardian should sign in to the account and choose Settings, then **Request account deletion**. If they cannot sign in, they can use "Forgot password" to have a reset link sent to the account's own email address.
  - That request goes through the existing authenticated privacy-deletion route.
  - Do not delete the account from the operator side, and do not disclose whether the address has an account.
- **No active member account, or a staff account.** The command refuses. Reply that no such account was found, without revealing whether the address ever existed. Staff accounts need a separate decision.

Never disclose or export any of the account's data to the requester. A parent export is not available.

## 3. Delete (route A only)

```sh
python manage.py delete_account --email-file "$ACCOUNT_EMAIL_FILE" --requester-email-file "$REQUESTER_EMAIL_FILE" \
  --reason "$CASE_REFERENCE" --apply --confirm-id "$ACCOUNT_PUBLIC_ID_FROM_PREVIEW"
```

`--apply` refuses unless:

- `--confirm-id` equals the public ID that the preview printed;
- the account is still guardian-managed;
- the requester is a recorded parent or guardian.

The command runs the existing privacy-deletion path (`accounts.privacy.delete_account`), the same one a member's own deletion request uses. It:

- removes the name, email address, password, reading progress, notes, saved items and lists, learning progress, preferences, consents, linked Google identity and pending email links;
- signs every device out and revokes download licences;
- withdraws every parent or guardian permission record for the account. Routine retention cleanup (`run_maintenance --apply-retention`) then deletes the record after its proof deadline: at least 7 days, never shortening a longer existing deadline;
- records `privacy.operator_deletion` and `privacy.account_anonymised`. The audit event holds the reason, the public account ID and keyed digests of the account and requester addresses, never the addresses themselves.

### Outcomes

| Outcome | What it means | What to do |
|---|---|---|
| Status `anonymised` | Deletion is complete. | Go to step 4. |
| `privacy_hold` or `awaiting_resolution` | The job is left `blocked`. A recorded legal hold or an unresolved payment must be reviewed first. | Do not remove hold markers to force completion. |
| `export_in_progress` | The job is left `pending`. | The maintenance worker retries it within minutes. Check that the job reaches `done`. |
| Unexpected failure, for example private export cleanup | The job is left `pending` for the worker. | Check that the job reaches `done`. |

If the command process dies, its job lease expires after 5 minutes and the maintenance worker takes the job over.

## 4. Close

- Reply to the parent or guardian that the account has been deleted, or say what is still pending and why.
- Do not include any of the child's data in the reply.
- Note that backup copies expire through the backup cycle in the privacy notice, and that business-mailbox copies of the request remain operator-managed.
- Record the outcome and the job ID in the private case register.

Parent or guardian deletion requests that were already queued in the app before 29 Nov 2026 still complete through the maintenance worker, but only while the account is still guardian-managed and active and the deletion grant is still current. If the reader has since declared "I'm 18 now", their queued guardian jobs and any queued `delete_account` job are cancelled. A `delete_account` job that is retried later also refuses (`operator_deletion_unavailable`) unless the account is still guardian-managed and active. The account is not deleted. Any other guardian route returns `410 child_accounts_unavailable`.
