"""Owned personal-data exports use streamed JSON and private object storage."""
import hashlib
import json
import tempfile
import time
from datetime import timedelta
from pathlib import Path
from django.conf import settings
from django.core.serializers.json import DjangoJSONEncoder
from django.db import transaction
from django.db.models import Q,F
from django.contrib.sessions.models import Session
from django.utils import timezone
from core.api import DomainError
from core.models import OperationReceipt,OutboxJob
from core.services import audit
from .models import User,Preferences,Consent,EmailActionToken,Device,MFARecoveryCode


def _iso(value):return value.isoformat().replace('+00:00','Z')


def _public_financial_details(snapshot):
    """Copy only member-facing document facts, never operator JSON or capabilities."""
    if not isinstance(snapshot,dict):return {}
    def pick(source,names):
        if not isinstance(source,dict):return {}
        return {name:source[name] for name in names if name in source and (source[name] is None or type(source[name]) in (str,int,bool,float))}
    result=pick(snapshot,('order_id','invoice_id','invoice_number','refund_id','amount_minor','currency','net_minor','tax_minor','issued_at','reason','local_test_document','sandbox'))
    recipient=pick(snapshot.get('recipient'),('member_id','name','display_name','email','address','city','state','postal_code','country','tax_id'))
    if recipient:result['recipient']=recipient
    finance=snapshot.get('finance')
    if isinstance(finance,dict):
        public=pick(finance,('net_minor','tax_minor','total_minor','currency'))
        issuer=pick(finance.get('issuer'),('legal_name','address','country','tax_id','gst_registration_status'))
        if issuer:public['issuer']=issuer
        tax=pick(finance.get('tax'),('label','basis','price_minor','tax_minor','currency','territory'))
        components=finance.get('tax',{}).get('components') if isinstance(finance.get('tax'),dict) else None
        if isinstance(components,list):tax['components']=[pick(item,('label','tax_minor','rate_bps')) for item in components if isinstance(item,dict)]
        if tax:public['tax']=tax
        if public:result['finance']=public
    return result


def _export_financial_row(row):
    row=dict(row)
    if 'line_snapshot' in row:row['line_snapshot']=_public_financial_details(row['line_snapshot'])
    if 'snapshot' in row:row['financial_details']=_public_financial_details(row.pop('snapshot'))
    return row


def _export_support_row(row):
    row=dict(row)
    for field in ('email','locale','category','message','order_id'):
        if not isinstance(row.get(field),str):row[field]=None
    return row


def _write_export(user,file,deadline,allowed_sections=None):
    from reader.models import Progress,Completion,Annotation,SavedItem,PersonalList,PersonalListItem,DownloadLicense
    from learning.models import LessonCompletion,QuizAttempt
    from billing.models import Order,Entitlement,Invoice,Refund,InvoiceRevision,Subscription,Mandate
    from .services import preferences_data
    encoder=DjangoJSONEncoder(ensure_ascii=False,separators=(',',':'))
    digest=hashlib.sha256();size=0
    def raw(value):
        nonlocal size
        if time.monotonic()>=deadline:raise DomainError('export_time_budget','Export exceeded its bounded processing window.',503)
        data=value.encode('utf-8');file.write(data);digest.update(data);size+=len(data)
    def value(value):
        for part in encoder.iterencode(value):raw(part)
    alias=getattr(settings,'PRIVACY_EXPORT_DB_ALIAS','default')
    pref=Preferences.objects.using(alias).filter(user=user).first();consent=Consent.objects.using(alias).filter(user=user).values('necessary_notice_version','analytics_opt_in','marketing_email_opt_in','updated_at').first()
    fields={'schema_version':1,'profile':{'member_id':str(user.public_id),'email':user.email,'display_name':user.display_name,'first_name':user.first_name,'last_name':user.last_name,'created_at':user.date_joined},'preferences':preferences_data(pref) if pref else None,'consents':consent}
    arrays={
        'progress':Progress.objects.filter(user=user).values('edition_id','revision_id','format','location','fraction_complete','version','updated_at'),
        'completion':Completion.objects.filter(user=user).values('edition_id','revision_id','format','is_complete','completed_at','version','updated_at'),
        'annotations':Annotation.objects.filter(user=user,deleted_at=None).values('id','revision_id','kind','range','color','note_text','quoted_text','created_at','updated_at'),
        'saved_items':SavedItem.objects.filter(user=user).values('edition_id','created_at'),
        'lists':PersonalList.objects.filter(user=user).values('id','name','created_at','updated_at'),
        'list_items':PersonalListItem.objects.filter(personal_list__user=user).values('personal_list_id','edition_id','sort_order','added_at'),
        'devices':Device.objects.filter(user=user).values('id','label','created_at','last_seen_at','expires_at','revoked_at'),
        'support_requests':OutboxJob.objects.filter(actor=user,kind='contact_support').values('id','created_at','completed_at','status',email=F('payload__email'),locale=F('payload__locale'),category=F('payload__category'),message=F('payload__message'),order_id=F('payload__order_id')),
        'downloads':DownloadLicense.objects.filter(user=user).values('id','device_id','revision_id','format','unit_ids','issued_at','expires_at','revoked_at'),
        'learning_completion':LessonCompletion.objects.filter(user=user).values('lesson_id','completed_at'),
        'quiz_attempts':QuizAttempt.objects.filter(user=user).values('id','quiz_id','quiz_version','status','answers','score','result','started_at','submitted_at'),
        'orders':Order.objects.filter(user=user).values('id','total_minor','currency','status','fulfillment_status','created_at','paid_at'),
        'entitlements':Entitlement.objects.filter(user=user).values('id','source','scope','edition_id','track_id','formats','valid_from','valid_until','status','revoked_at'),
        'invoices':Invoice.objects.filter(Q(order__user=user)|Q(subscription__user=user)).values('id','order_id','subscription_id','current_revision_id','number','amount_minor','currency','line_snapshot','period_start','period_end','revision','issued_at'),
        'invoice_revisions':InvoiceRevision.objects.filter(Q(invoice__order__user=user)|Q(invoice__subscription__user=user)).values('id','invoice_id','refund_id','kind','sequence','number','amount_minor','currency','created_at','snapshot'),
        'subscriptions':Subscription.objects.filter(user=user).values('id','plan_id','status','provider_status','cancel_at_period_end','current_period_start','current_period_end','paid_through','next_charge_at','mandate_id','version'),
        'mandates':Mandate.objects.filter(user=user,subscription__user=user).values('id','status','revocation_pending','method','created_at','revoked_at','version',subscription_id=F('subscription__id')),
        'refunds':Refund.objects.filter(payment__order__user=user).values('id','amount_minor','proposed_amount_minor','currency','status','created_at','processed_at'),
    }
    from learning.models import ClassroomSession
    arrays['classroom_sessions']=ClassroomSession.objects.filter(teacher=user).values('edition_id','unit_id','started_at')
    from learning.models import Certificate
    arrays['certificates']=Certificate.objects.filter(user=user).values('id','track_id','display_name','lessons_completed','issued_at')
    from .models import SignupAttribution
    arrays['signup_attribution']=SignupAttribution.objects.filter(user=user).values('source','campaign','content','landing_path','created_at')
    from core.models import PassInterest
    arrays['pass_interest']=PassInterest.objects.filter(user=user).values('choice','notify','created_at','updated_at')
    from .models import BillingResidence
    arrays['billing_residence']=BillingResidence.objects.filter(user=user).values('country','edge_country','declared_at','notice_version','version')
    from .models import GuardianAuthorization
    arrays['guardian_authorizations_given']=GuardianAuthorization.objects.filter(guardian=user).values('id','prospective_subject_id','jurisdiction','purpose','notice_version','method','status','created_at','reviewed_at','expires_at','withdrawn_at','claimed_at')
    arrays['guardian_authorizations_received']=GuardianAuthorization.objects.filter(child=user).values('id','jurisdiction','purpose','notice_version','method','status','created_at','reviewed_at','expires_at','withdrawn_at','claimed_at')
    from django.apps import apps
    if apps.is_installed('allauth.account'):
        from allauth.account.models import EmailAddress
        from allauth.socialaccount.models import SocialAccount
        arrays['email_addresses']=EmailAddress.objects.filter(user=user).values('email','verified','primary')
        arrays['linked_identities']=SocialAccount.objects.filter(user=user).values('provider','uid','date_joined')
    if allowed_sections is not None:
        fields={k:v for k,v in fields.items() if k=='schema_version' or k in allowed_sections}
        arrays={k:v for k,v in arrays.items() if k in allowed_sections}
    raw('{');first=True
    for name,item in fields.items():
        if not first:raw(',')
        first=False;value(name);raw(':');value(item)
    for name,rows in arrays.items():
        raw(',');value(name);raw(':[');first=True
        for row in rows.using(alias).iterator(chunk_size=200):
            if not first:raw(',')
            first=False;value(_export_financial_row(row) if name in ('invoices','invoice_revisions') else _export_support_row(row) if name=='support_requests' else row)
        raw(']')
    raw('}');file.flush();file.seek(0)
    return size,digest.hexdigest()


def create_export(job,max_seconds=45):
    if job.payload.get('guardian_authorization_id'):
        from .guardian import _job_authority
        with transaction.atomic():_job_authority(job)
    from library import storage
    deadline=time.monotonic()+max_seconds
    user=User.objects.using(getattr(settings,'PRIVACY_EXPORT_DB_ALIAS','default')).filter(pk=job.actor_id,is_active=True).first()
    if not user:raise DomainError('account_unavailable','This account is unavailable.',409)
    if job.payload.get('session_epoch',user.session_epoch)!=user.session_epoch:
        raise DomainError('account_changed','A fresh privacy export is required.',409)
    prepared=job.payload.get('prepared_export')
    if prepared and storage.private_exists(prepared['storage_key']):
        storage.verify_private(prepared['storage_key'],prepared['bytes'],prepared['sha256'],'application/json',max_seconds=max_seconds)
        if job.payload.get('guardian_authorization_id'):
            with transaction.atomic():_job_authority(job)
        return prepared
    # Scratch file is discarded after upload; immutable metadata is persisted before the provider call.
    with tempfile.TemporaryFile('w+b') as file:
        size,sha=_write_export(user,file,deadline,allowed_sections=job.payload.get('guardian_export_sections') if job.payload.get('guardian_authorization_id') else None)
        key=f'exports/{user.public_id}/{job.id}-{sha}.json'
        result={'storage_key':key,'sha256':sha,'bytes':size,'content_type':'application/json',
            'expires_at':_iso(timezone.now()+timedelta(seconds=getattr(settings,'PRIVACY_EXPORT_TTL_SECONDS',604800)))}
        with transaction.atomic():
            if job.payload.get('guardian_authorization_id'):_job_authority(job)
            current_job=OutboxJob.objects.select_for_update().get(pk=job.pk)
            if current_job.status!='claimed' or current_job.lease_owner!=job.lease_owner:raise DomainError('job_lease_lost','The export was cancelled or reassigned.',409)
            payload=dict(current_job.payload);payload['prepared_export']=result;payload['export_keys']=sorted(set(payload.get('export_keys',[]))|{key})
            current_job.payload=payload;current_job.save(update_fields=['payload'])
        if hasattr(storage,'put_private_file'):storage.put_private_file(key,file,'application/json',size,sha,max_seconds=max(1,deadline-time.monotonic()))
        else:
            if size>4*1024*1024:raise DomainError('export_adapter_unavailable','Streaming export storage must be configured.',503)
            storage.put_private(key,file.read(),'application/json')
    current=User.objects.filter(pk=user.pk,is_active=True,session_epoch=user.session_epoch).exists()
    if not current:
        storage.delete_private(key)
        raise DomainError('account_changed','The account changed while preparing this export.',409)
    if job.payload.get('guardian_authorization_id'):
        with transaction.atomic():_job_authority(job)
    return result


def delete_account(job):
    from billing.models import Order,LegacyLiability,Refund,Subscription,Mandate
    from reader.services import delete_personal_data
    from reader.models import DownloadLicense
    from learning.models import LessonCompletion,QuizAttempt
    from library import storage
    with transaction.atomic():
        if job.payload.get('guardian_authorization_id'):
            from .guardian import _job_authority
            _job_authority(job)
        user=User.objects.select_for_update().filter(pk=job.actor_id).first()
        if not user:return {'status':'already_removed','retained_categories':[]}
        from .retention import _held,_row_held
        current=OutboxJob.objects.select_for_update().get(pk=job.pk)
        # Fix round 3: an operator-requested deletion (delete_account command) acts only on a
        # still guardian-managed, active account. The user row is locked above. A retry after
        # this job already anonymised the account (export cleanup) is still allowed.
        if current.payload.get('operator_request') and not (user.guardian_managed and user.is_active) and 'delete_export_keys' not in current.payload:
            raise DomainError('operator_deletion_unavailable','The account is no longer guardian-managed and active; it can be deleted only from its own Settings.',409)
        # Existing recorded holds apply equally to explicit deletion and routine
        # retention. Never erase held support/export material by deleting its actor.
        if _held(user.pk) or _row_held(current):
            raise DomainError('privacy_hold','A recorded legal or retention hold requires review before deletion. Contact sales@reoenterprise.org; deletion is not complete.',409)
        # Reuse the same hold rules with bounded-memory batches and one marker
        # query per batch, rather than querying actor/target holds for every job.
        from itertools import islice
        from core.models import AuditEvent
        related_rows=OutboxJob.objects.select_for_update().filter(actor=user).exclude(pk=current.pk).only('id','actor_id','payload','result').iterator(chunk_size=100)
        while batch:=list(islice(related_rows,100)):
            markers=set(AuditEvent.objects.filter(action__in=['legal.hold','retention.hold'],entity_kind='OutboxJob',entity_id__in=[str(row.pk) for row in batch]).values_list('entity_kind','entity_id'))
            if any(_row_held(row,actor_held=False,held_targets=markers) for row in batch):
                raise DomainError('privacy_hold','A recorded hold on account material requires review before deletion. Contact sales@reoenterprise.org; deletion is not complete.',409)
        if (Order.objects.filter(user=user).filter(Q(status__in=['creating','created','pending'])|Q(fulfillment_status__in=['refund_pending','review'])).exists()
            or LegacyLiability.objects.filter(user=user,status='unresolved').exists()
            or Refund.objects.filter(payment__order__user=user,status__in=['requested','approved','submitted','pending']).exists()):
            raise DomainError('awaiting_resolution','Outstanding payments or refunds require resolution before deletion.',409)
        future_billing=Subscription.objects.filter(user=user,provider_subscription_id__isnull=False).exclude(provider_subscription_id='').exclude(provider__in=['unconfigured','local_test']).exclude(status__in=['cancelled','completed','expired']).exclude(mandate__status__in=['cancelled','expired'],mandate__revocation_pending=False).exists()
        if future_billing or Mandate.objects.filter(user=user,revocation_pending=True).exists():
            raise DomainError('awaiting_resolution','Open Settings > Billing to resolve subscription cancellation or pending mandate revocation before deleting this account.',409)
        # An already-claimed export completes/cancels before deletion; don't race an upload of erased data.
        if OutboxJob.objects.filter(actor=user,kind='privacy_export',status='claimed',locked_until__gt=timezone.now()).exists():
            raise DomainError('export_in_progress','The current export is finishing; deletion will retry.',503)
        retained_categories=['account_security_records']
        if (Order.objects.filter(user=user).exists() or LegacyLiability.objects.filter(user=user).exists()
            or Subscription.objects.filter(user=user).exists() or Mandate.objects.filter(user=user).exists()):
            retained_categories.append('financial_obligations')
        keys=set(current.payload.get('delete_export_keys',[]))
        for artifact in OutboxJob.objects.filter(actor=user,kind='privacy_export').values('payload','result'):
            if artifact['result'].get('storage_key'):keys.add(artifact['result']['storage_key'])
            keys.update(artifact['payload'].get('export_keys',[]))
            if artifact['payload'].get('prepared_export',{}).get('storage_key'):keys.add(artifact['payload']['prepared_export']['storage_key'])
        authority={k:current.payload[k] for k in ('guardian_authorization_id','guardian_requester_id') if k in current.payload}
        current.payload={'delete_export_keys':sorted(keys),'delete_retained_categories':retained_categories,**authority};current.save(update_fields=['payload'])
        now=timezone.now()
        from learning.models import Certificate
        Certificate.objects.filter(user=user).delete()
        from learning.models import ClassroomSession
        ClassroomSession.objects.filter(teacher=user).delete()
        delete_personal_data(user);LessonCompletion.objects.filter(user=user).delete();QuizAttempt.objects.filter(user=user).delete()
        DownloadLicense.objects.filter(user=user,revoked_at=None).update(revoked_at=now)
        Session.objects.filter(session_key__in=user.devices.exclude(session_id=None).values_list('session_id',flat=True)).delete()
        user.devices.filter(revoked_at=None).update(revoked_at=now,version=F('version')+1)
        user.email=f'deleted-{user.public_id}@invalid.local';user.display_name='';user.first_name='';user.last_name='';user.is_active=False;user.is_verified=False;user.session_epoch+=1;user.version+=1;user.set_unusable_password();user.save()
        from django.apps import apps
        if apps.is_installed('allauth.account'):
            from allauth.account.models import EmailAddress
            from allauth.socialaccount.models import SocialAccount
            SocialAccount.objects.filter(user=user).delete();EmailAddress.objects.filter(user=user).delete()
        from .models import SignupAttribution
        SignupAttribution.objects.filter(user=user).delete()
        from core.models import PassInterest
        PassInterest.objects.filter(user=user).delete()
        # The account is already inactive here, so maison_residence_lock_guard allows the removal; orders keep their market.
        from .models import BillingResidence
        BillingResidence.objects.filter(user=user).delete()
        Preferences.objects.filter(user=user).delete();Consent.objects.filter(user=user).delete();EmailActionToken.objects.filter(user=user).delete();MFARecoveryCode.objects.filter(user=user).delete()
        from django.apps import apps
        if apps.is_installed('django_otp.plugins.otp_totp'):
            from django_otp.plugins.otp_totp.models import TOTPDevice
            TOTPDevice.objects.filter(user=user).delete()
        personal=Q(kind__startswith='annotation.')|Q(kind__startswith='list.')|Q(kind__startswith='progress.')|Q(kind__startswith='completion.')|Q(kind__startswith='saved.')
        OperationReceipt.objects.filter(actor=user).filter(personal).delete()
        OutboxJob.objects.filter(actor=user,kind__in=['email_action','privacy_export','contact_support']).update(status='cancelled',payload={},result={},lease_owner='',locked_until=None)
        from .models import GuardianAuthorization
        from .guardian import _revoke_child_sessions
        managed_children=list(GuardianAuthorization.objects.filter(guardian=user,purpose='account_processing',child__guardian_managed=True).exclude(child=user).values_list('child_id',flat=True).distinct())
        for child_id in sorted(managed_children):_revoke_child_sessions(child_id)
        GuardianAuthorization.objects.filter(Q(child=user)|Q(guardian=user)).update(status='withdrawn',withdrawn_at=now,evidence_sha256='',claim_sha256='',claim_expires_at=None,reviewer=None)
        from .enrollment import DIRECT_PARENT_METHOD
        for permission in GuardianAuthorization.objects.filter(Q(child=user)|Q(guardian=user),jurisdiction='IN',method=DIRECT_PARENT_METHOD):
            policy=getattr(settings,'GUARDIAN_AUTHORIZATION_POLICIES',{}).get(f'IN:{permission.purpose}:{permission.notice_version}:{permission.method}',{})
            permission.expires_at=now;permission.retain_until=now+timedelta(seconds=policy.get('record_retention_seconds',604800));permission.save(update_fields=['expires_at','retain_until'])
        GuardianAuthorization.objects.filter(reviewer=user).update(reviewer=None)
        audit(user,'privacy.account_anonymised',user)
    # Exact export keys survive provider failures in the deletion job payload; retries are idempotent.
    for key in keys:storage.delete_private(key)
    return {'status':'anonymised','retained_categories':retained_categories}


def cleanup_expired_exports(limit=20,max_seconds=20):
    """Revoke delivery before deletion; persist exact retry keys before storage I/O."""
    from library import storage
    if type(limit)!=int or not 1<=limit<=100:raise ValueError('limit must be1–100')
    if not 0<max_seconds<=60:raise ValueError('max_seconds must be positive and<=60')
    deadline=time.monotonic()+max_seconds;now=timezone.now();stamp=_iso(now)
    candidates=OutboxJob.objects.filter(kind='privacy_export').exclude(status='claimed').filter(
        Q(payload__export_cleanup_pending=True)|Q(result__expires_at__lte=stamp)|Q(payload__prepared_export__expires_at__lte=stamp)
    ).filter(Q(payload__export_cleanup_completed__isnull=True)|Q(payload__export_cleanup_completed=False))
    # Reserve a bounded scan using the existing actorless checkpoint pattern.
    # Advance across held/failed prefixes; external deletion never holds its lock.
    checkpoint_key='retention:privacy-exports:v1'
    OutboxJob.objects.get_or_create(dedupe_key=checkpoint_key,defaults={
        'kind':'retention_checkpoint','status':'done','not_before':now,'completed_at':now,'payload':{'after':None}})
    with transaction.atomic():
        checkpoint=OutboxJob.objects.select_for_update(skip_locked=True).filter(dedupe_key=checkpoint_key,kind='retention_checkpoint').first()
        if checkpoint is None:return {'cleaned':0,'failed':0,'busy':True}
        cursor=checkpoint.payload.get('after') if isinstance(checkpoint.payload,dict) else None
        if cursor:
            import uuid
            try:cursor=uuid.UUID(cursor)
            except (ValueError,TypeError,AttributeError):cursor=None
        if cursor:candidates=candidates.filter(pk__gt=cursor)
        batch=list(candidates.order_by('pk').values_list('id',flat=True)[:limit+1])
        identifiers=batch[:limit]
        checkpoint.payload={'after':str(identifiers[-1]) if len(batch)>limit else None}
        checkpoint.completed_at=now;checkpoint.save(update_fields=['payload','completed_at'])
    cleaned=failed=0
    for identifier in identifiers:
        if time.monotonic()>=deadline:break
        with transaction.atomic():
            job=OutboxJob.objects.select_for_update(skip_locked=True).filter(pk=identifier).first()
            from .retention import _row_held
            if job is None or job.status=='claimed' or _row_held(job) or job.payload.get('export_cleanup_completed'):continue
            payload=dict(job.payload);result=dict(job.result)
            keys=set(payload.get('export_cleanup_keys',[]))|set(payload.get('export_keys',[]))
            for source in [result,payload.get('prepared_export',{})]:
                if source.get('storage_key'):keys.add(source['storage_key'])
            payload.update(export_cleanup_pending=True,export_cleanup_keys=sorted(keys))
            result['delivery_until']=stamp
            if job.status!='done':job.status='cancelled'
            job.payload=payload;job.result=result;job.save(update_fields=['status','payload','result'])
        # Never clear the durable keys on partial/unknown provider outcome.
        try:
            for key in sorted(keys):
                if time.monotonic()>=deadline:raise DomainError('cleanup_time_budget','Cleanup will retry.',503)
                storage.delete_private(key)
        except Exception:
            failed+=1;continue
        with transaction.atomic():
            job=OutboxJob.objects.select_for_update().get(pk=identifier)
            payload=dict(job.payload)
            payload.update(export_cleanup_pending=False,export_cleanup_completed=True)
            for field in ['export_cleanup_keys','export_keys','prepared_export']:payload.pop(field,None)
            job.payload=payload;job.save(update_fields=['payload'])
        cleaned+=1
    return {'cleaned':cleaned,'failed':failed}
