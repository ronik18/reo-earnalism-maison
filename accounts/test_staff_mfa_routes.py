import tempfile
import uuid
from pathlib import Path
from unittest.mock import patch
from django.test import Client, TestCase, override_settings
from operations.models import ReviewItem
from operations.test_review import login, make_user


@override_settings(STAFF_MFA_REQUIRED=True)
class StaffPageMFATests(TestCase):
    def setUp(self):
        self.owner = make_user('d1-owner@example.test')
        self.client = Client()
        login(self.client, self.owner)

    def assertMFA(self, response):
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response['Location'], '/en/settings/?mfa=required')

    def test_staff_review_page_requires_mfa(self):
        item = ReviewItem.objects.create(kind='clearance', ref='x/a.json', sha256='0' * 64, summary={})
        self.assertMFA(self.client.get('/en/staff/review/'))
        response = self.client.post('/en/staff/review/', {'item': str(item.pk), 'decision': 'approve'})
        self.assertMFA(response)
        before = ReviewItem.objects.get(pk=item.pk)
        self.assertEqual(before.status, item.status)
        self.assertIsNone(before.decided_at)

    def test_staff_review_cover_requires_mfa(self):
        self.assertMFA(self.client.get(f'/en/staff/review/{uuid.uuid4()}/cover/front.jpg'))

    def test_bn_staff_route_requires_mfa(self):
        # /bn/ is a compatibility redirect to /en/ (web.middleware); the followed request must still hit MFA.
        response = self.client.get('/bn/staff/review/', follow=True)
        self.assertEqual(response.redirect_chain[-1][0], '/en/settings/?mfa=required')
        from accounts.middleware import STAFF_PAGE
        self.assertTrue(STAFF_PAGE.match('/bn/staff/review/'))

    def test_mfa_verified_staff_unchanged(self):
        with patch('accounts.mfa.verified_device', return_value=object()):
            response = self.client.get('/en/staff/review/')
        self.assertEqual(response.status_code, 200)

    def test_non_staff_prefix_lookalike_not_redirected(self):
        self.assertNotEqual(self.client.get('/en/staffing/').get('Location'), '/en/settings/?mfa=required')
