"""Adult account declarations, without an identity vendor, in every territory.

Owner instruction, 29 Nov 2026: "Do not collect any child's data anywhere."
Every new account needs a self-declared 18+ capacity. These records establish
what the account holder declared, not an independent proof of age or identity.
The retired India parent method's constants remain only to recognise kept rows.
"""
from django.conf import settings
from core.api import DomainError
from core.services import audit

ACCOUNT_NOTICE_VERSION='india-account-v1'
PARENT_NOTICE_VERSION='india-parent-v1'
DIRECT_PARENT_METHOD='india-parent-electronic-v1'
ACCOUNT_FIELDS={'account_capacity','account_notice_version','account_terms_consent'}
PARENT_FIELDS={'parent_declared_adult','guardian_permission','account_notice_version','account_terms_consent'}


def enabled():
    """The India-first launch flag; it no longer gates any adult account route."""
    return getattr(settings,'INDIA_FIRST_LAUNCH_ENABLED',False) is True


def account_mode(territory):
    """Every territory is 'adult_only' (owner instruction, 29 Nov 2026); unknown fails closed."""
    return 'adult_only'


def adult_declaration(data,territory=None):
    """Account notice consent and an 18+ declaration before any account is created.

    Owner instruction, 29 Nov 2026: "Do not collect any child's data anywhere."
    This applies in every territory and environment; no 'open' mode remains.
    """
    if data.get('account_notice_version')!=ACCOUNT_NOTICE_VERSION or data.get('account_terms_consent') is not True:
        raise DomainError('account_permission_required','Agree to the service terms and account notice to continue.',422)
    if data.get('account_capacity')!='adult':
        raise DomainError('adult_declaration_required','Confirm that you are 18 or older to create an account. Earnalism accounts are for adults only.',422)
    return {'account_capacity':'adult','account_notice_version':ACCOUNT_NOTICE_VERSION,'account_terms_consent':True}


def record_adult(user,declaration,purpose):
    if declaration is not None:
        audit(user,'account.capacity_declared',user,{'purpose':purpose,**declaration,'assurance':'self_declaration'})


def parent_declaration(data):
    """Retired 29 Nov 2026: no parent/guardian route creates a child account anywhere."""
    from .guardian import enabled as guardian_enabled
    guardian_enabled()


def become_independent_with_password(request,email,password,*,password_consent=None,account_capacity=None,account_notice_version=None,account_terms_consent=None):
    """Keep the same account; expired guardian authority cannot block this route.

    Current password and verified mailbox bind the declaration to the account.
    The declaration itself is not independently verified age evidence.
    """
    from django.contrib.auth import authenticate
    from django.db import transaction
    from django.db.models import F
    from django.utils import timezone
    from . import services
    from .guardian import _revoke_child_sessions
    from .models import User,GuardianAuthorization,EmailActionToken
    from datetime import timedelta
    from .password_consent import record_password_purpose_consent
    declaration=adult_declaration({'account_capacity':account_capacity,'account_notice_version':account_notice_version,'account_terms_consent':account_terms_consent})
    # Same account-wide guess guard as sign-in (security finding F1/F2): no
    # email-only lockout bucket, and every failure counts toward one cap.
    email=services._email(email);stamp=services.reserve_password_attempt(request,email)
    user=authenticate(request,email=email,password=password)
    if user is None or not user.is_verified:raise DomainError('invalid_credentials','Your account identity could not be confirmed.',403)
    services.release_password_attempt(email,stamp)
    with transaction.atomic():
        # Renewal locks the existing household before its grant. Acquire those
        # same User rows first: deferred grant FK checks can otherwise request a
        # parent KEY SHARE at commit while renewal waits for our child row.
        household=set(GuardianAuthorization.objects.filter(child_id=user.pk).values_list('guardian_id',flat=True))|{user.pk}
        locked={row.pk:row for row in User.objects.select_for_update().filter(pk__in=household).order_by('pk')}
        user=locked.get(user.pk)
        if user is None or not user.is_active or not user.is_verified or not user.check_password(password):
            raise DomainError('invalid_credentials','Your account identity could not be confirmed.',403)
        if user.guardian_managed:
            rows=GuardianAuthorization.objects.select_for_update().filter(child=user,status__in=['pending','authorized'])
            rows.update(status='withdrawn',withdrawn_at=timezone.now(),claim_sha256='',claim_expires_at=None,version=F('version')+1)
            for row in GuardianAuthorization.objects.filter(child=user,jurisdiction='IN',method=DIRECT_PARENT_METHOD,status='withdrawn'):
                policy=getattr(settings,'GUARDIAN_AUTHORIZATION_POLICIES',{}).get(f'IN:{row.purpose}:{row.notice_version}:{row.method}',{})
                row.expires_at=timezone.now();row.retain_until=row.expires_at+timedelta(seconds=policy.get('record_retention_seconds',604800));row.save(update_fields=['expires_at','retain_until'])
            user.guardian_managed=False;user.version+=1;user.save(update_fields=['guardian_managed','version'])
            _revoke_child_sessions(user.pk)
            EmailActionToken.objects.filter(user=user,consumed_at=None).update(consumed_at=timezone.now())
            # A former parent's queued request can no longer act on this adult's account.
            from core.models import OutboxJob
            from django.db.models import Q
            OutboxJob.objects.filter(Q(payload__has_key='guardian_authorization_id')|Q(payload__operator_request=True),actor=user,kind__startswith='privacy_',status__in=['pending','blocked','claimed']).update(
                status='cancelled',result={'status':'cancelled_independent_capacity'},lease_owner='',locked_until=None)
            audit(user,'account.independent_capacity',user,{'notice_version':declaration['account_notice_version'],'assurance':'self_declaration'})
        record_password_purpose_consent(user,'reauthentication',password_consent)
        record_adult(user,declaration,'independent_capacity')
    if request.user.is_authenticated and request.user.pk==user.pk:services.logout_member(request)
    return {'status':'delivery_pending'}
