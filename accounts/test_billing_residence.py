"""Declared billing residence: trusted edge match, service territories, notice version, audit (spec 3.1)."""
import json
from django.conf import settings
from django.db import IntegrityError, transaction
from django.test import RequestFactory, TestCase, override_settings
from django.utils import timezone
from core.api import DomainError
from core.models import AuditEvent
from . import residence, views
from .models import BillingResidence, User

TERRITORIES = ('IN', 'US', 'GB', 'BR', 'SG', 'MY', 'ID', 'PH', 'TH')


@override_settings(MAISON_SERVICE_TERRITORIES=TERRITORIES)
class BillingResidenceTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user('resident@example.test', 'Local-Fixture-Password-47', is_verified=True)
        self.notice = settings.PRIVACY_NOTICE_VERSION

    def refused(self, code, *args):
        with self.assertRaises(DomainError) as error:
            residence.declare(self.user, *args)
        self.assertEqual(error.exception.code, code)
        return error.exception

    def test_declaration_requires_matching_edge(self):
        error = self.refused('residence_edge_mismatch', 'US', 'GB', self.notice)
        self.assertEqual(error.status, 422)
        self.assertFalse(BillingResidence.objects.exists())

    def test_declaration_outside_service_territories_refused(self):
        error = self.refused('residence_unavailable', 'CA', 'CA', self.notice)
        self.assertEqual(error.status, 422)
        self.assertFalse(BillingResidence.objects.exists())

    def test_stale_or_unknown_notice_version_refused(self):
        for stale in ('billing-residence-v1', 'earnalism-privacy-2026-01-01-v0', ''):
            self.refused('residence_notice_stale', 'US', 'US', stale)
        self.assertFalse(BillingResidence.objects.exists())

    def test_declaration_is_audited_and_versioned(self):
        row = residence.declare(self.user, 'US', 'US', self.notice)
        self.assertEqual((row.country, row.edge_country, row.notice_version, row.version), ('US', 'US', self.notice, 1))
        event = AuditEvent.objects.get(actor=self.user, action='account.billing_residence_declared')
        self.assertEqual((event.detail['country'], event.detail['edge_country'], event.detail['notice_version']), ('US', 'US', self.notice))
        moved = residence.declare(self.user, 'GB', 'GB', self.notice)
        self.assertEqual((moved.country, moved.version), ('GB', 2))
        self.assertEqual(AuditEvent.objects.filter(action='account.billing_residence_declared').count(), 2)
        self.assertEqual(AuditEvent.objects.filter(action='account.billing_residence_declared').order_by('-created_at', '-id').first().detail['previous_country'], 'US')

    def test_stale_expected_version_conflicts(self):
        residence.declare(self.user, 'US', 'US', self.notice)
        with self.assertRaises(DomainError) as error:
            residence.declare(self.user, 'GB', 'GB', self.notice, expected_version=0)
        self.assertEqual((error.exception.code, error.exception.status), ('version_conflict', 412))

    def test_unverified_member_cannot_declare(self):
        User.objects.filter(pk=self.user.pk).update(is_verified=False)
        self.refused('email_verification_required', 'US', 'US', self.notice)

    def test_db_rejects_country_edge_mismatch(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            BillingResidence.objects.create(user=self.user, country='US', edge_country='GB', declared_at=timezone.now(), notice_version=self.notice)
        with self.assertRaises(IntegrityError), transaction.atomic():
            BillingResidence.objects.create(user=self.user, country='us', edge_country='us', declared_at=timezone.now(), notice_version=self.notice)


@override_settings(MAISON_SERVICE_TERRITORIES=TERRITORIES)
class BillingResidenceApiTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user('api-resident@example.test', 'Local-Fixture-Password-47', is_verified=True)

    def call(self, method, territory, body=None, if_match='"v0"'):
        factory = RequestFactory()
        extra = {'HTTP_IF_MATCH': if_match} if if_match else {}
        if method == 'GET':
            request = factory.get('/api/v1/me/billing-residence')
        else:
            request = factory.put('/api/v1/me/billing-residence', data=json.dumps(body), content_type='application/json', **extra)
        request.user, request.territory, request.request_id = self.user, territory, 'synthetic-trace'
        return views.billing_residence(request)

    def test_api_put_uses_trusted_edge(self):
        response = self.call('PUT', 'GB', {'country': 'US', 'notice_version': settings.PRIVACY_NOTICE_VERSION})
        self.assertEqual(response.status_code, 422)
        self.assertEqual(json.loads(response.content)['code'], 'residence_edge_mismatch')
        self.assertFalse(BillingResidence.objects.exists())

    def test_api_round_trip(self):
        empty = json.loads(self.call('GET', 'US').content)
        self.assertEqual((empty['country'], empty['version'], empty['current_notice_version']), (None, 0, settings.PRIVACY_NOTICE_VERSION))
        response = self.call('PUT', 'US', {'country': 'US', 'notice_version': empty['current_notice_version']})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['ETag'], '"v1"')
        body = json.loads(response.content)
        self.assertEqual((body['country'], body['version'], body['notice_version']), ('US', 1, settings.PRIVACY_NOTICE_VERSION))
        self.assertTrue(body['declared_at'].endswith('Z'))

    def test_api_refuses_body_edge_field_and_missing_precondition(self):
        notice = settings.PRIVACY_NOTICE_VERSION
        self.assertEqual(self.call('PUT', 'US', {'country': 'US', 'notice_version': notice, 'edge_country': 'US'}).status_code, 422)
        self.assertEqual(self.call('PUT', 'US', {'country': 'US', 'notice_version': notice}, if_match=None).status_code, 428)
        self.assertFalse(BillingResidence.objects.exists())
