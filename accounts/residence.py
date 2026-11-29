"""Declared billing residence (spec 3.1, C1; preflight F13, F14).

The country is accepted only when it equals the trusted edge country (`request.territory`, never a client field) and
lies inside MAISON_SERVICE_TERRITORIES. The notice version stored is the one the server currently shows; a stale or
unknown value is refused. The residence lock (paid order, active/past-due subscription, pending refund) is enforced
by billing's `maison_residence_lock_guard` trigger; this module maps that database refusal to `residence_locked` and
never imports billing.
"""
import re

from django.conf import settings
from django.db import IntegrityError, transaction
from django.utils import timezone

from core.api import DomainError
from core.services import audit, locked_actor
from .models import BillingResidence

LOCK_GUARD = 'maison_residence_lock_guard'


def current_notice_version() -> str:
    """The account notice shown with the declaration: the current privacy notice version (read at call time, so a
    notice revision makes every older value stale)."""
    return settings.PRIVACY_NOTICE_VERSION


def residence_data(user) -> dict:
    from .services import iso
    row = BillingResidence.objects.filter(user_id=user.pk).first()
    return {'country': row.country if row else None, 'declared_at': iso(row.declared_at) if row else None,
            'notice_version': row.notice_version if row else None, 'current_notice_version': current_notice_version(),
            'version': row.version if row else 0}


def declare(user, country: str, edge_territory: str, notice_version: str, *, expected_version=None) -> BillingResidence:
    if not isinstance(country, str) or not re.fullmatch('[A-Z]{2}', country):
        raise DomainError('validation_error', 'Choose your country of residence.', 422)
    if country != edge_territory:
        raise DomainError('residence_edge_mismatch', 'Purchases are available from your country of residence. Declare it from there.', 422)
    if country not in settings.MAISON_SERVICE_TERRITORIES:
        raise DomainError('residence_unavailable', 'Earnalism is not yet available in that country.', 422)
    if notice_version != current_notice_version():
        raise DomainError('residence_notice_stale', 'Read the current notice, then declare your residence again.', 422)
    with transaction.atomic():
        actor = locked_actor(user)
        if not actor.is_verified:
            raise DomainError('email_verification_required', 'Verify your email before continuing.', 403)
        row = BillingResidence.objects.select_for_update().filter(user=actor).first()
        current = row.version if row else 0
        if expected_version is not None and expected_version != current:
            raise DomainError('version_conflict', 'Billing residence changed.', 412, residence_data(actor))
        previous = row.country if row else None
        now = timezone.now()
        try:
            with transaction.atomic():
                if row is None:
                    row = BillingResidence.objects.create(user=actor, country=country, edge_country=edge_territory,
                                                          declared_at=now, notice_version=notice_version)
                else:
                    row.country, row.edge_country, row.declared_at, row.notice_version = country, edge_territory, now, notice_version
                    row.version += 1
                    row.save()
        except IntegrityError as error:
            if LOCK_GUARD in str(error):
                raise DomainError('residence_locked', 'Your country of residence cannot change while a paid order, subscription or refund is open.', 409, residence_data(actor))
            raise
        audit(actor, 'account.billing_residence_declared', row,
              {'country': country, 'edge_country': edge_territory, 'notice_version': notice_version,
               'previous_country': previous, 'version': row.version})
    return row
