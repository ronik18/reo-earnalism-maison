from django.db import migrations
from django.utils import timezone

# Task 3 queued Paddle receipts that blocked with `handler_not_enabled` until the Paddle reconciliation handler existed.
# Transaction and subscription receipts are handled now (billing.paddle_lifecycle.process_event), so they are due again;
# the job still re-reads the resource from Paddle's API before any effect (C6). Adjustment receipts keep waiting for the
# refund handler. Nothing is created or deleted; reversing leaves the re-armed jobs as they are.


def requeue_waiting_receipts(apps, schema_editor):
    OutboxJob = apps.get_model('core', 'OutboxJob')
    waiting = OutboxJob.objects.filter(kind='payment_event_reconcile', status='blocked', error_code='handler_not_enabled',
                                       payload__provider='paddle')
    for job in waiting:
        if str(job.payload.get('event_type', '')).split('.')[0] in ('transaction', 'subscription'):
            job.status = 'pending'; job.error_code = ''; job.attempts = 0; job.not_before = timezone.now()
            job.save(update_fields=['status', 'error_code', 'attempts', 'not_before'])


class Migration(migrations.Migration):
    dependencies = [('billing', '0017_residence_lock'), ('core', '0001_initial')]
    operations = [migrations.RunPython(requeue_waiting_receipts, migrations.RunPython.noop)]
