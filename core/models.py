import uuid
from django.conf import settings
from django.db import models
from django.db.models import Q


class OperationReceipt(models.Model):
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    operation_id = models.UUIDField()
    kind = models.CharField(max_length=64)
    request_sha256 = models.CharField(max_length=64)
    http_status = models.PositiveSmallIntegerField()
    response = models.JSONField()
    resulting_version = models.PositiveBigIntegerField(null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()

    class Meta:
        db_table = 'maison_operation_receipt'
        constraints = [
            models.UniqueConstraint(fields=['actor', 'operation_id'], name='maison_receipt_actor_operation_uq'),
            models.CheckConstraint(condition=Q(http_status__gte=200, http_status__lt=300), name='maison_receipt_success_status'),
        ]
        indexes = [models.Index(fields=['expires_at'], name='maison_receipt_expiry_idx')]


class OutboxJob(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    kind = models.CharField(max_length=64)
    dedupe_key = models.CharField(max_length=200, unique=True)
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL)
    payload = models.JSONField(default=dict)
    status = models.CharField(max_length=12, default='pending', choices=[(v,v) for v in ['pending','claimed','done','blocked','dead','cancelled']])
    attempts = models.PositiveSmallIntegerField(default=0)
    not_before = models.DateTimeField()
    lease_owner = models.CharField(max_length=100, blank=True)
    locked_until = models.DateTimeField(null=True)
    error_code = models.CharField(max_length=64, blank=True)
    result = models.JSONField(default=dict)
    created_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True)

    class Meta:
        db_table = 'maison_outbox'
        indexes = [models.Index(fields=['status','not_before'], name='maison_outbox_due_idx')]
        constraints = [models.CheckConstraint(condition=Q(attempts__lte=7), name='maison_outbox_attempt_bound')]


class AuditEvent(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL)
    action = models.CharField(max_length=64)
    entity_kind = models.CharField(max_length=64)
    entity_id = models.CharField(max_length=100)
    detail = models.JSONField(default=dict)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'maison_audit'
        indexes = [models.Index(fields=['entity_kind','entity_id','created_at'], name='maison_audit_entity_idx')]


class FunnelDailyCount(models.Model):
    """One counter per (day, event, title, format, region). Aggregates only: no IP, user, device, session or URL."""
    day = models.DateField()
    event = models.CharField(max_length=24)
    title = models.UUIDField(null=True, blank=True)
    format = models.CharField(max_length=6, blank=True, default='')
    region = models.CharField(max_length=2)
    count = models.PositiveBigIntegerField()

    class Meta:
        db_table = 'maison_funnel_daily_count'
        constraints = [
            models.UniqueConstraint(fields=['day', 'event', 'title', 'format', 'region'], nulls_distinct=False, name='maison_funnel_daily_uq'),
            models.CheckConstraint(condition=Q(count__gte=1), name='maison_funnel_count_positive'),
            models.CheckConstraint(condition=Q(region__regex=r'^[A-Z]{2}$'), name='maison_funnel_region_code'),
            models.CheckConstraint(name='maison_funnel_event_fields', condition=(
                Q(event='title_viewed', title__isnull=False, format='')
                | Q(event='preview_started', title__isnull=False, format__in=['read', 'listen'])
                | (Q(event='auth_completed', format__in=['', 'read', 'listen', 'watch']) & (Q(title__isnull=False) | Q(format='')))
                | Q(event__in=['chapter_started', 'preview_finished', 'chapter_finished'], title__isnull=False, format='read')
                | Q(event__in=['format_switched', 'play_mode_changed'], title__isnull=False, format__in=['listen', 'watch'])
                | Q(event__in=['pass_prompt_shown', 'pass_prompt_answered'], title__isnull=True, format='listen')
            )),
        ]


class PassInterest(models.Model):
    """A member's one answer to "what should the Pass include". Removed with the account, included in the export."""
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='pass_interest')
    choice = models.CharField(max_length=8, choices=[('audio', 'audio'), ('parts', 'parts'), ('both', 'both'), ('neither', 'neither')])
    notify = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'maison_pass_interest'
        constraints = [models.CheckConstraint(condition=Q(choice__in=['audio', 'parts', 'both', 'neither']), name='maison_pass_interest_choice')]
