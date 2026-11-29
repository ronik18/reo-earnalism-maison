from django.db import migrations
from django.utils import timezone

# Adjustment receipts (refunds, chargebacks) that Task 3 queued and 0018 left blocked with `handler_not_enabled` are due
# again now that the refund handler exists (billing.refunds.apply_adjustment). The job still re-reads the adjustment
# from Paddle's API before any effect (C6). Nothing is created or deleted; reversing leaves the re-armed jobs as they are.


def requeue_waiting_adjustments(apps, schema_editor):
    OutboxJob = apps.get_model('core', 'OutboxJob')
    waiting = OutboxJob.objects.filter(kind='payment_event_reconcile', status='blocked', error_code='handler_not_enabled',
                                       payload__provider='paddle')
    for job in waiting:
        if str(job.payload.get('event_type', '')).startswith('adjustment.'):
            job.status = 'pending'; job.error_code = ''; job.attempts = 0; job.not_before = timezone.now()
            job.save(update_fields=['status', 'error_code', 'attempts', 'not_before'])


class Migration(migrations.Migration):
    dependencies = [('billing', '0019_paddle_running_subscription_once'), ('core', '0001_initial')]
    operations = [migrations.RunPython(requeue_waiting_adjustments, migrations.RunPython.noop)]
