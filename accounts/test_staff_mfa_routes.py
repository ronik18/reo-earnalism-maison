from unittest.mock import patch
from django.test import Client, TestCase, override_settings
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

    # No staff page is left (the review page was removed, 23 December 2026); the /staff/ guard stays for any path.
    def test_any_staff_path_requires_mfa(self):
        self.assertMFA(self.client.get('/en/staff/anything/'))
        self.assertMFA(self.client.post('/en/staff/anything/', {}))

    def test_bn_staff_route_requires_mfa(self):
        # /bn/ is a compatibility redirect to /en/ (web.middleware); the followed request must still hit MFA.
        response = self.client.get('/bn/staff/anything/', follow=True)
        self.assertEqual(response.redirect_chain[-1][0], '/en/settings/?mfa=required')
        from accounts.middleware import STAFF_PAGE
        self.assertTrue(STAFF_PAGE.match('/bn/staff/anything/'))

    def test_mfa_verified_staff_is_not_redirected(self):
        with patch('accounts.mfa.verified_device', return_value=object()):
            response = self.client.get('/en/staff/review/')
        self.assertEqual(response.status_code, 404)  # the removed review page

    def test_non_staff_prefix_lookalike_not_redirected(self):
        self.assertNotEqual(self.client.get('/en/staffing/').get('Location'), '/en/settings/?mfa=required')
