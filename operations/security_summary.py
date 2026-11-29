"""The probe-secret security summary for the security monitor (spec section 7, Task E2).

Booleans, modes, classes and counts only: no secret, URL, host, email, user id or key value ever
appears here. Every value reports what the running app actually does; a value the app cannot measure
is ``None``, never a reassuring constant.
"""
import os
import re
from datetime import timedelta
from functools import lru_cache

from django.conf import settings
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.utils import timezone

from operations.runtime_role import OWNER_FLAGS, runtime_role_report

SCHEMA_VERSION = 1
# How offline copies are stored on the device today. client/downloads.tsx and the offline worker keep
# pieces as plain blobs in IndexedDB; Task A6 (encrypted, account-bound) changes this to
# 'encrypted_account_bound'. Never claim encryption before A6 ships.
OFFLINE_STORAGE_IMPLEMENTATION = 'plain'
# reader/download_services.py caps a licence at 24 hours (now + timedelta(hours=24)) = 1 day; A6 moves it to 30.
OFFLINE_LICENCE_MAX_DAYS = 1
# Rate policies whose refusals are counted. Member and public policies use 'api_<policy>' buckets; the
# public auth policies' identity buckets use the contract limit too (their extra IP-wide buckets are not).
COUNTED_POLICIES = {'member_read': 'api_member_read', 'member_write': 'api_member_write', 'progress': 'api_progress',
                    'sync': 'api_sync', 'media_grant': 'api_media_grant', 'checkout': 'api_checkout',
                    'public_read': 'api_public_read', 'search': 'api_search',
                    'authentication': 'public_authentication_identity', 'email_action': 'public_email_action_identity',
                    'registration': 'public_registration_ip'}
_COMMIT = re.compile(r'[0-9a-f]{40}')


@lru_cache(maxsize=1)
def _rate_policies():
    import json
    return json.loads((settings.BASE_DIR / 'contracts/openapi.yaml').read_text())['x-rate-policies']


def razorpay_key_class(key_id):
    """'test', 'live', 'unset' or 'other' from the key id's public prefix; the key itself is never returned."""
    if not key_id:
        return 'unset'
    if key_id.startswith('rzp_test_'):
        return 'test'
    if key_id.startswith('rzp_live_'):
        return 'live'
    return 'other'


def _runtime_role():
    try:
        report = runtime_role_report(connection)
    except Exception:
        return None, None
    return report['is_owner'], {flag: report[flag] for flag in OWNER_FLAGS}


def _pending_migrations():
    try:
        executor = MigrationExecutor(connection)
        return len(executor.migration_plan(executor.loader.graph.leaf_nodes()))
    except Exception:
        return None


def _staff():
    from django.db.models import Exists, OuterRef, Q
    from django_otp.plugins.otp_totp.models import TOTPDevice
    from accounts.models import User
    staff = User.objects.filter(Q(is_staff=True) | Q(is_superuser=True), is_active=True)
    confirmed = TOTPDevice.objects.filter(user=OuterRef('pk'), confirmed=True)
    return {'active': staff.count(), 'without_confirmed_mfa': staff.exclude(Exists(confirmed)).count()}


def _rate_limited(now):
    """Windows that started in the last 24 h and went over their limit, among buckets not yet cleaned up.

    Expired buckets are deleted by cleanup_rate_buckets, so this is a lower bound (``rate_limited_basis``).
    """
    from accounts.models import RateLimitBucket
    policies, out = _rate_policies(), {}
    for name, purpose in COUNTED_POLICIES.items():
        policy = policies.get(name)
        if not policy:
            continue
        seconds = int(policy['window_seconds'])
        first = int((now - timedelta(hours=24)).timestamp()) // seconds
        out[name] = RateLimitBucket.objects.filter(purpose=purpose, window__gte=first,
                                                   count__gt=int(policy['requests'])).count()
    return out


def _security_alerts_pending():
    from core.models import OutboxJob
    return OutboxJob.objects.filter(kind='security_alert', status__in=('pending', 'claimed', 'blocked')).count()


def build_summary(now=None):
    now = now or timezone.now()
    features = getattr(settings, 'FEATURES', {})
    offline = bool(features.get('offline_text_audio'))
    is_owner, role = _runtime_role()
    commit = os.environ.get('RENDER_GIT_COMMIT', '').strip().lower()
    ledger = bool(getattr(settings, 'MAISON_CONTENT_LEDGER', False))
    return {
        'schema_version': SCHEMA_VERSION,
        'commit': commit if _COMMIT.fullmatch(commit) else None,
        'static_release_id': getattr(settings, 'STATIC_RELEASE_ID', '') or None,
        'environment': settings.ENVIRONMENT,
        'debug': bool(settings.DEBUG),
        'features': {name: bool(features.get(name)) for name in ('audio', 'video', 'offline_text_audio', 'video_download')},
        'offline_storage': OFFLINE_STORAGE_IMPLEMENTATION if offline else 'none',
        'offline_licence_max_days': OFFLINE_LICENCE_MAX_DAYS,
        'free_access': bool(getattr(settings, 'FREE_ACCESS_ENABLED', False)),
        'razorpay': {'enabled': bool(getattr(settings, 'RAZORPAY_ENABLED', False)),
                     'mode': getattr(settings, 'RAZORPAY_MODE', 'test'),
                     'key_prefix_class': razorpay_key_class(getattr(settings, 'RAZORPAY_KEY_ID', ''))},
        'paddle': {'enabled': bool(getattr(settings, 'PADDLE_ENABLED', False)),
                   'environment': getattr(settings, 'PADDLE_ENV', 'sandbox')},
        'security_event_logging': bool(getattr(settings, 'SECURITY_EVENT_LOGGING', False)),
        'staff_mfa_required': bool(getattr(settings, 'STAFF_MFA_REQUIRED', not settings.LOCAL)),
        'media_storage': getattr(settings, 'MEDIA_STORAGE_BACKEND', 'local'),
        'content_ledger': ledger,
        'runtime_role_is_owner': is_owner,
        'runtime_role': role,
        'pending_migrations': _pending_migrations(),
        'staff': _staff(),
        'last_24h': {
            'rate_limited': _rate_limited(now),
            'rate_limited_basis': 'retained_windows',
            # Holds come from the content ledger (Task B2); with the ledger off there are none.
            'content_holds_new': 0,
            'content_holds_active': 0,
            # Signature failures are answered 400 and logged per request, not stored: unknown here.
            'webhook_signature_failures': None,
            # Per-directive CSP report counts arrive with Task D3; none are collected before it.
            'csp_reports': {},
            'security_alerts_pending': _security_alerts_pending(),
        },
    }
