"""Operator-run deletion of an account a parent or guardian created before 29 Nov 2026.

Owner instruction, 29 Nov 2026: "Do not collect any child's data anywhere."
The command uses the existing privacy-deletion path (``accounts.privacy.delete_account``):
the same holds, obligations, export cleanup and guardian-row withdrawal apply as
for a member's own deletion request. Management-shell access is the authorization
boundary. See operations/CHILD_ACCOUNT_DELETION_RUNBOOK.md.

Only guardian-managed accounts are deleted here, and only on a request from an
email address recorded as that account's parent or guardian
(``--requester-email-file``): the relationship is on record, so the request is
the recorded manager's.
Any other account was created with its own 18+ declaration; deleting it needs
proof from its own mailbox, which only the account's own Settings route has
(sign in, then Settings > Request account deletion). There is no operator
deletion-confirmation email, so this command refuses those accounts.

The email address is read from a file or stdin (``--email-file PATH`` or ``-``),
never from argv, so it stays out of the process list and shell history.
"""
import json
import sys
import uuid
from datetime import timedelta

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

RETRYABLE = {'export_in_progress', 'temporarily_unavailable'}


class Command(BaseCommand):
    help = ('Preview, then with --apply --confirm-id <public id> delete or anonymise one guardian-managed '
            'account through the existing privacy-deletion path, with an audit record.')

    def add_arguments(self, parser):
        parser.add_argument('--email-file', required=True,
                            help='File holding the account email address on its first line, or - to read it from stdin.')
        parser.add_argument('--reason', required=True, help='Opaque case reference or short reason; no child details.')
        parser.add_argument('--apply', action='store_true', help='Delete now; the default is a nonmutating preview.')
        parser.add_argument('--confirm-id', help='With --apply: the account public ID printed by the preview.')
        parser.add_argument('--requester-email-file',
                            help='File (or - for stdin) holding the email address the request came from; it must be a recorded parent or guardian of the account.')

    def read_email(self, source):
        if source == '-' and getattr(self, '_stdin_used', False):
            raise CommandError('Only one of --email-file and --requester-email-file can read from stdin.')
        self._stdin_used = getattr(self, '_stdin_used', False) or source == '-'
        try:
            if source == '-':
                line = sys.stdin.readline()
            else:
                with open(source, encoding='utf-8') as handle:
                    line = handle.readline()
        except OSError:
            raise CommandError('The email file could not be read.') from None
        return line.strip()

    def handle(self, *args, **options):
        from core.api import DomainError
        from core.models import OutboxJob
        from core.services import audit
        from accounts.models import GuardianAuthorization, User
        from accounts import privacy
        from accounts.services import _digest, _email
        reason = (options['reason'] or '').strip()
        if not 3 <= len(reason) <= 200 or any(c in reason for c in '\r\n'):
            raise CommandError('A one-line reason of 3-200 characters is required.')
        try:
            email = _email(self.read_email(options['email_file']))
        except DomainError as error:
            raise CommandError(error.message) from None
        user = User.objects.filter(email=email, is_active=True).first()
        if user is None:
            raise CommandError('No active member account has that email address.')
        if user.is_staff or user.is_superuser:
            raise CommandError('This is a staff account; staff accounts are not deleted with this command.')
        summary = {'dry_run': not options['apply'], 'account': str(user.public_id), 'guardian_managed': user.guardian_managed,
                   'guardian_rows': GuardianAuthorization.objects.filter(child=user).count() + GuardianAuthorization.objects.filter(guardian=user).count()}
        recorded = set(User.objects.filter(guardian_authorizations_given__child=user).values_list('email', flat=True))
        requester = None
        if options.get('requester_email_file'):
            try:
                requester = _email(self.read_email(options['requester_email_file']))
            except DomainError as error:
                raise CommandError(error.message) from None
            summary['requester_is_recorded_guardian'] = requester in recorded
        if not options['apply']:
            if not user.guardian_managed:
                summary['refusal'] = 'not_guardian_managed'
            self.stdout.write(json.dumps(summary, sort_keys=True))
            return
        if not options['confirm_id']:
            raise CommandError('--apply needs --confirm-id with the account public ID printed by the preview.')
        if options['confirm_id'].strip().lower() != str(user.public_id):
            raise CommandError('The --confirm-id does not match this account. Run the preview again; nothing was deleted.')
        if not user.guardian_managed:
            raise CommandError('This account was created with its own 18+ declaration, so deletion needs proof from its own '
                               'mailbox. Ask the person to sign in (a password reset link can be sent to the account address) '
                               'and use Settings > Request account deletion. Nothing was deleted.')
        if requester is None or requester not in recorded:
            raise CommandError('The request must come from an email address recorded as this account\'s parent or guardian '
                               '(--requester-email-file). Ask the requester to write from that address. Nothing was deleted.')
        now = timezone.now()
        with transaction.atomic():
            # Claimed with a lease, so the maintenance worker reclaims it if this process dies.
            job = OutboxJob.objects.create(kind='privacy_delete', actor=user, dedupe_key=f'privacy:{user.public_id}:operator:{uuid.uuid4()}',
                                           payload={'session_epoch': user.session_epoch, 'operator_request': True},
                                           status='claimed', lease_owner='operator-delete-account', not_before=now,
                                           locked_until=now + timedelta(seconds=300), attempts=1)
            audit(None, 'privacy.operator_deletion', job, {'reason': reason, 'account': str(user.public_id),
                                                           'email_sha256': _digest(email), 'guardian_managed': True,
                                                           'requester_email_sha256': _digest(requester)})
        try:
            result = privacy.delete_account(job)
        except DomainError as error:
            retry = error.code in RETRYABLE
            OutboxJob.objects.filter(pk=job.pk).update(status='pending' if retry else 'blocked', error_code=error.code, lease_owner='',
                                                       locked_until=None, not_before=timezone.now() + timedelta(minutes=2))
            if retry:
                raise CommandError(f'Deletion is not complete yet ({error.code}); the maintenance worker will retry this job.') from None
            raise CommandError(f'Deletion is not complete: {error.code}. {error.message}') from None
        except Exception:
            # For example private export cleanup failed; the worker retries the same idempotent job.
            OutboxJob.objects.filter(pk=job.pk).update(status='pending', error_code='delivery_failed', lease_owner='', locked_until=None, not_before=timezone.now())
            raise CommandError('Deletion did not finish; the maintenance worker will retry this job.') from None
        OutboxJob.objects.filter(pk=job.pk).update(status='done', result=result, completed_at=timezone.now(), lease_owner='', locked_until=None)
        self.stdout.write(json.dumps({**summary, 'job': str(job.pk), **result}, sort_keys=True))
