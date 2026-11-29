"""Operator-run account deletion, for example when a parent asks us to delete a child's account.

Owner instruction, 29 Nov 2026: "Do not collect any child's data anywhere."
The command uses the existing privacy-deletion path (``accounts.privacy.delete_account``):
the same holds, obligations, export cleanup and guardian-row withdrawal apply as
for a member's own deletion request. Management-shell access is the authorization
boundary. See operations/CHILD_ACCOUNT_DELETION_RUNBOOK.md.
"""
import json
import uuid

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone


class Command(BaseCommand):
    help = ('Preview, then with --apply delete or anonymise one member account through the existing '
            'privacy-deletion path, and record an audit event with the operator reason.')

    def add_arguments(self, parser):
        parser.add_argument('--email', required=True, help='The account email address to delete.')
        parser.add_argument('--reason', required=True, help='Opaque case reference or short reason; no child details.')
        parser.add_argument('--apply', action='store_true', help='Delete now; the default is a nonmutating preview.')

    def handle(self, *args, **options):
        from core.api import DomainError
        from core.models import OutboxJob
        from core.services import audit
        from accounts.models import GuardianAuthorization, User
        from accounts.privacy import delete_account
        from accounts.services import _digest, _email
        reason = (options['reason'] or '').strip()
        if not 3 <= len(reason) <= 200 or any(c in reason for c in '\r\n'):
            raise CommandError('A one-line reason of 3-200 characters is required.')
        try:
            email = _email(options['email'])
        except DomainError as error:
            raise CommandError(error.message) from None
        user = User.objects.filter(email=email, is_active=True).first()
        if user is None:
            raise CommandError('No active member account has that email address.')
        if user.is_staff or user.is_superuser:
            raise CommandError('This is a staff account; staff accounts are not deleted with this command.')
        summary = {'dry_run': not options['apply'], 'account': str(user.public_id), 'guardian_managed': user.guardian_managed,
                   'guardian_rows': GuardianAuthorization.objects.filter(child=user).count() + GuardianAuthorization.objects.filter(guardian=user).count()}
        if not options['apply']:
            self.stdout.write(json.dumps(summary, sort_keys=True))
            return
        with transaction.atomic():
            job = OutboxJob.objects.create(kind='privacy_delete', actor=user, dedupe_key=f'privacy:{user.public_id}:operator:{uuid.uuid4()}',
                                           payload={'session_epoch': user.session_epoch, 'operator_request': True},
                                           status='claimed', lease_owner='operator-delete-account', not_before=timezone.now(), attempts=1)
            audit(None, 'privacy.operator_deletion', job, {'reason': reason, 'account': str(user.public_id),
                                                           'email_sha256': _digest(email), 'guardian_managed': user.guardian_managed})
        try:
            result = delete_account(job)
        except DomainError as error:
            OutboxJob.objects.filter(pk=job.pk).update(status='blocked', error_code=error.code, lease_owner='')
            raise CommandError(f'Deletion is not complete: {error.code}. {error.message}') from None
        except Exception:
            # For example private export cleanup failed; the worker retries the same idempotent job.
            OutboxJob.objects.filter(pk=job.pk).update(status='pending', error_code='delivery_failed', lease_owner='', not_before=timezone.now())
            raise CommandError('Deletion did not finish; the maintenance worker will retry this job.') from None
        OutboxJob.objects.filter(pk=job.pk).update(status='done', result=result, completed_at=timezone.now(), lease_owner='', locked_until=None)
        self.stdout.write(json.dumps({**summary, 'job': str(job.pk), **result}, sort_keys=True))
