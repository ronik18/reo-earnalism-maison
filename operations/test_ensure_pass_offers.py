from io import StringIO

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase

from billing.models import Offer


class EnsurePassOffersTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.staff = User.objects.create_user('staff-offers@example.test', 'Synthetic-Staff-Passphrase-47', is_staff=True, is_verified=True)
        self.plain = User.objects.create_user('plain-offers@example.test', 'Synthetic-Plain-Passphrase-47', is_verified=True)

    def run_cmd(self, *args):
        out = StringIO()
        call_command('ensure_pass_offers', *args, stdout=out)
        return out.getvalue()

    def test_founding_creates_two_draft_offers_and_is_idempotent(self):
        text = self.run_cmd('founding', f'--actor-id={self.staff.pk}')
        self.assertIn('founding-pass-month', text)
        self.assertIn('founding-pass-year', text)
        offers = Offer.objects.order_by('code')
        self.assertEqual([(o.code, o.price_minor, o.currency) for o in offers], [('founding-pass-month', 9900, 'INR'), ('founding-pass-year', 99900, 'INR')])
        self.assertFalse(any(o.approved or o.active for o in offers))
        self.assertTrue(all(o.test_only for o in offers))
        self.run_cmd('founding', f'--actor-id={self.staff.pk}')
        self.assertEqual(Offer.objects.count(), 2)

    def test_a_non_staff_or_missing_actor_is_refused_and_nothing_is_created(self):
        for args in (['founding', f'--actor-id={self.plain.pk}'], ['founding'], ['founding', '--actor-id=999999']):
            with self.assertRaises(CommandError):
                self.run_cmd(*args)
        self.assertEqual(Offer.objects.count(), 0)

    def test_status_lists_offers_without_writing(self):
        self.assertIn('offers: 0', self.run_cmd('status'))
