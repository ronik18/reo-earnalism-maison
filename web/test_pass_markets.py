"""Pass page per market (spec section 8; owner answer O2; preflight F1, F27, F28, F34).

States: free access (unchanged free page), no residence (the question, nothing pre-selected), residence differs from
the edge country (the rule, no price), a country without a paid plan, and the IN/US/GB offers with their own wording.
US and GB carry the "Founding member" label and price lock exactly as India's (O2). Prices come from the offers.
"""
import json
import re
from types import SimpleNamespace

from django.contrib.auth import get_user_model
from django.contrib.auth.models import AnonymousUser
from django.test import RequestFactory, TestCase, override_settings
from django.utils import timezone

from billing import founding, market_pass
from billing.models import Offer, Order
from billing.subscription_models import BillingPlan
from billing.testing import declare_residence
from .i18n import STRINGS
from .views import checkout, pass_page

PRICE_IDS = {'pass-us-month': 'pri_01fixtureusmonth0000000000', 'pass-us-year': 'pri_01fixtureusyear00000000000',
             'pass-gb-month': 'pri_01fixturegbmonth0000000000', 'pass-gb-year': 'pri_01fixturegbyear00000000000'}
MARKETS = dict(PADDLE_ENABLED=True, PADDLE_ENV='sandbox', PADDLE_API_KEY='pdl_sdbx_apikey_fixture', PADDLE_CLIENT_TOKEN='test_fixturetoken',
               PADDLE_WEBHOOK_SECRETS=('pdl_ntfset_fixture_current',), PADDLE_PRICE_IDS=PRICE_IDS, PADDLE_LIVE_APPROVED=False,
               FREE_ACCESS_ENABLED=False, MAISON_SANDBOX_QUALIFIERS=frozenset(),
               MAISON_SERVICE_TERRITORIES=('IN', 'US', 'GB', 'BR', 'SG', 'MY', 'ID', 'PH', 'TH'), MAISON_PAID_MARKETS=('IN', 'US', 'GB'))
NEW_KEYS = ('residence_question', 'residence_option_IN', 'residence_option_US', 'residence_option_GB', 'residence_edge_rule',
            'residence_mismatch', 'no_paid_plan_here', 'pass_in_prepaid', 'pass_us_price', 'pass_gb_price', 'pass_renews',
            'paddle_seller', 'price_lock', 'manage_payment_method', 'founding_member', 'rate_limited', 'pass_in_once',
            'pass_us_tax', 'pass_gb_tax', 'pass_closed')
LOCK = 'Your price stays the same for as long as you stay a member.'
US_PRICE = 'USD 3.99/month or USD 39/year, plus applicable sales tax calculated at checkout.'
GB_PRICE = 'GBP 3.49/month or GBP 34/year, VAT included.'


@override_settings(**MARKETS)
class PassMarketTests(TestCase):
    def setUp(self):
        self.staff = get_user_model().objects.create_superuser('pass-markets-staff@example.test', 'Local-Pass-Markets-Strong47')
        self.serial = 0

    def member(self, country=None, **extra):
        self.serial += 1
        user = get_user_model().objects.create_user(f'pass-market-{self.serial}@example.test', 'Local-Pass-Markets-Strong47',
                                                    is_verified=True, **extra)
        if country:
            declare_residence(user, country)
        return user

    def render(self, user=None, territory='US', path='/en/pass/'):
        request = RequestFactory().get(path)
        request.user = user or AnonymousUser()
        request.territory = territory
        request.resolver_match = SimpleNamespace(url_name='pass')
        request.session = {}
        return pass_page(request, 'en').content.decode()

    def main(self, user=None, territory='US'):
        return self.render(user, territory).split('id="main"', 1)[1].split('</main>', 1)[0]

    def open_market(self, market, test_only=False):
        plans = market_pass.ensure_market_plans(self.staff, market)
        BillingPlan.objects.filter(pk__in=[p.pk for p in plans.values()]).update(merchant_approved_at=timezone.now())
        market_pass.activate_market_plans(self.staff, market)
        Offer.objects.filter(code__startswith=f'pass-{market.lower()}-').update(test_only=test_only)

    def open_india(self, test_only=False):
        founding.ensure_founding_plans(self.staff)
        Offer.objects.filter(code__in=['founding-pass-month', 'founding-pass-year']).update(approved=True, active=True, test_only=test_only)
        BillingPlan.objects.filter(offer__code__startswith='founding-pass-').update(merchant_approved_at=timezone.now())

    # --- Free access on ---

    def test_free_access_page_unchanged_for_us_member(self):
        self.open_market('US')
        user = self.member('US')
        with override_settings(FREE_ACCESS_ENABLED=True):
            html = self.main(user)
        self.assertNotIn('USD', html)
        self.assertNotIn(STRINGS['pass_us_price'][0].split(' {')[0], html)
        self.assertNotIn('Sold by Paddle.com', html)
        self.assertIn(STRINGS['free_pass_title'][0], html)
        self.assertIn('<s>₹99</s>', html)
        self.assertNotIn('commerce-island', html)
        self.assertNotIn('residence-form', html)

    def test_free_access_hides_residence_question_from_ordinary_members(self):
        with override_settings(FREE_ACCESS_ENABLED=True):
            html = self.main(self.member())
        self.assertNotIn('Where do you live?', html)
        self.assertIn(STRINGS['free_pass_title'][0], html)

    # --- Residence ---

    def test_undeclared_member_sees_residence_question_without_preselection(self):
        html = self.main(self.member())
        self.assertIn('Where do you live?', html)
        radios = re.findall(r'<input[^>]*type="radio"[^>]*>', html)
        self.assertEqual(len(radios), 3)
        self.assertEqual(sorted(re.search(r'value="(\w+)"', r).group(1) for r in radios), ['GB', 'IN', 'US'])
        for radio in radios:
            self.assertNotRegex(radio, r'\bchecked\b')
        for code in ('IN', 'US', 'GB'):
            self.assertIn(STRINGS[f'residence_option_{code}'][0], html)
        self.assertIn(STRINGS['residence_edge_rule'][0], html)
        self.assertNotIn('USD', html)
        self.assertNotIn('commerce-island', html)  # no offers beside the question

    def test_edge_mismatch_shows_rule_and_no_price(self):
        self.open_market('US')
        self.open_market('GB')
        html = self.main(self.member('US'), territory='GB')
        self.assertIn('Purchases are available from your country of residence.', html)
        for word in ('USD', 'GBP', 'Sold by Paddle.com', 'residence-form', 'commerce-island'):
            self.assertNotIn(word, html)

    def test_brazil_member_sees_no_paid_plan(self):
        self.open_market('US')
        for country in ('BR', 'SG', 'MY', 'ID', 'PH', 'TH'):
            for user in (self.member(country), self.member()):  # declared, or not yet declared
                html = self.main(user, territory=country)
                self.assertIn('There is no paid plan in your country yet.', html, country)
                for word in ('USD', 'GBP', 'INR', 'Where do you live?', 'commerce-island'):
                    self.assertNotIn(word, html, country)

    # --- Market offers ---

    def test_us_open_shows_usd_tax_and_seller_lines(self):
        self.open_market('US')
        html = self.main(self.member('US'))
        self.assertIn('Founding member: ' + US_PRICE + ' ' + LOCK, html)
        self.assertIn('USD 3.99/month or USD 39/year, plus applicable sales tax', html)
        self.assertNotIn('Renews automatically', html)  # once, on each card (the island), not also on the page
        self.assertIn('Sold by Paddle.com, our reseller and merchant of record.', html)
        self.assertIn('href="/en/settings/"', html)
        self.assertIn('commerce-island', html)
        self.assertNotIn('GBP', html)
        self.assertNotIn('INR', html)

    def test_gb_open_shows_vat_included(self):
        self.open_market('GB')
        html = self.main(self.member('GB'), territory='GB')
        self.assertIn('Founding member: ' + GB_PRICE + ' ' + LOCK, html)
        self.assertIn('GBP 3.49/month or GBP 34/year, VAT included', html)
        self.assertNotIn('Renews automatically', html)
        self.assertIn('Sold by Paddle.com', html)
        self.assertNotIn('sales tax', html)
        self.assertNotIn('USD', html)

    def test_in_open_shows_prepaid_not_renewing(self):
        self.open_india()
        html = self.main(self.member('IN'), territory='IN')
        self.assertIn('Founding member: INR 99/month or INR 999/year — ' + LOCK[0].lower() + LOCK[1:], html)
        self.assertIn('INR 99 for a month or INR 999 for a year. Paid once; it does not renew.', html)
        self.assertNotIn('Renews automatically', html)
        self.assertNotIn('Paddle', html)
        self.assertNotIn('Manage or cancel', html)  # nothing renews: no cancel wording

    def bootstrap(self, user, territory='US'):
        html = self.render(user, territory)
        return json.loads(html.split('<script id="commerce-bootstrap" type="application/json">', 1)[1].split('</script>', 1)[0])

    def test_closed_market_with_nothing_purchasable_shows_pass_closed(self):
        user = self.member('US')
        html = self.main(user)
        self.assertNotIn('USD', html)
        self.assertNotIn('Founding member', html)
        self.assertIn('The Pass is not on sale in your country right now.', html)
        self.assertFalse(self.bootstrap(user)['list_offers'])

    def test_closed_market_with_purchasable_test_offer_carries_tax_and_seller_lines(self):
        # Sandbox, free access off: checkout accepts the test-only offer, but the production price copy stays closed.
        self.open_market('US', test_only=True)
        user = self.member('US')
        html = self.main(user)
        self.assertNotIn('The Pass is not on sale', html)
        self.assertNotIn('USD 3.99/month', html)
        boot = self.bootstrap(user)
        self.assertEqual(boot['market_state'], 'closed')
        self.assertTrue(boot['list_offers'])
        self.assertEqual(boot['offer_terms']['USD'], {'tax': 'Plus applicable sales tax, calculated at checkout.', 'lock': LOCK,
                                                      'seller': 'Sold by Paddle.com, our reseller and merchant of record.'})
        self.assertEqual(boot['offer_terms']['GBP']['tax'], 'VAT included.')
        self.assertNotIn('seller', boot['offer_terms']['INR'])
        from billing.checkout import eligible
        eligible(user, Offer.objects.get(code='pass-us-month'), 'US')  # the card the island lists can be bought

    def test_open_market_lists_offers_with_their_lines(self):
        self.open_market('GB')
        boot = self.bootstrap(self.member('GB'), territory='GB')
        self.assertTrue(boot['list_offers'])
        self.assertEqual(boot['offer_terms']['GBP']['seller'], 'Sold by Paddle.com, our reseller and merchant of record.')

    def test_test_only_offer_is_not_shown_in_production_pages(self):
        self.open_market('US', test_only=True)
        self.assertNotIn('USD', self.main(self.member('US')))

    def test_prices_come_from_offers_not_copy(self):
        for key in NEW_KEYS:
            for value in STRINGS[key]:
                self.assertIsNone(re.search(r'[0-9০-৯]', value), key)
        # F34: changing an offer's price changes the rendered US/GB price.
        self.open_market('US')
        self.open_market('GB')
        Offer.objects.filter(code='pass-us-month').update(price_minor=449)
        Offer.objects.filter(code='pass-us-year').update(price_minor=4450)
        Offer.objects.filter(code='pass-gb-month').update(price_minor=399)
        Offer.objects.filter(code='pass-gb-year').update(price_minor=3900)
        us = self.main(self.member('US'))
        self.assertIn('USD 4.49/month or USD 44.50/year', us)
        self.assertNotIn('USD 3.99', us)
        gb = self.main(self.member('GB'), territory='GB')
        self.assertIn('GBP 3.99/month or GBP 39/year, VAT included', gb)
        self.assertNotIn('GBP 3.49', gb)

    def test_returning_india_member_sees_their_price_locked_version(self):
        self.open_india()
        user = self.member('IN')
        first = Offer.objects.get(code='founding-pass-month')
        Order.objects.create(user=user, offer=first, operation_id='00000000-0000-4000-8000-000000000901', request_sha256='0' * 64,
                             status='paid', paid_at=timezone.now(), currency='INR', total_minor=first.price_minor, market='IN',
                             provider='razorpay', offer_snapshot={'offer_version': first.version}, expires_at=timezone.now())
        for code, price in (('founding-pass-month', 12900), ('founding-pass-year', 129900)):
            old = Offer.objects.get(code=code)
            Offer.objects.create(code=code, version=old.version + 1, name=old.name, kind=old.kind, market='IN', provider='razorpay',
                                 formats=old.formats, price_minor=price, currency='INR', duration_seconds=old.duration_seconds,
                                 terms_version=old.terms_version, approved=True, active=True, test_only=False)
        for unit in ('month', 'year'):
            plan = BillingPlan.objects.create(offer=Offer.objects.get(code=founding.SPECS[unit]['code'], version=2), interval_unit=unit)
            BillingPlan.objects.filter(pk=plan.pk).update(merchant_approved_at=timezone.now())
        self.assertIn('INR 99/month or INR 999/year', self.main(user, territory='IN'))  # the version they keep
        self.assertIn('INR 129/month or INR 1299/year', self.main(self.member('IN'), territory='IN'))  # newcomers

    def test_no_countdown_or_prechecked_input(self):
        self.open_market('US')
        self.open_india()
        pages = [self.main(self.member('US')), self.main(self.member('IN'), territory='IN'), self.main(self.member())]
        for html in pages:
            lowered = html.lower()
            for word in ('countdown', 'hurry', 'limited time', 'spots left', 'ends in'):
                self.assertNotIn(word, lowered)
            self.assertNotRegex(lowered, r'\bchecked\b')

    def test_bengali_strings_exist_for_new_keys(self):
        for key in NEW_KEYS:
            english, bengali = STRINGS[key]
            self.assertTrue(english and bengali, key)
            self.assertRegex(bengali, r'[ঀ-৿]', key)
        for key in ('pass_in_prepaid', 'pass_us_price', 'pass_gb_price'):
            for value in STRINGS[key]:
                self.assertIn('{month}', value)
                self.assertIn('{year}', value)

    def test_rate_limited_message_says_wait_and_retry(self):
        english = STRINGS['rate_limited'][0]
        self.assertIn('too fast', english)
        self.assertIn('wait a minute', english)
        from .views import error_page
        request = RequestFactory().get('/en/explore/')
        request.user = AnonymousUser()
        request.resolver_match = SimpleNamespace(url_name='explore')
        response = error_page(request, 'en', 'rate_limited', 429)
        self.assertEqual(response.status_code, 429)
        self.assertIn(english, response.content.decode())

    # --- Sandbox qualifier (owner answer O3): free access stays on for everyone else ---

    def test_qualifier_sees_test_offer_while_free_access_stays_on(self):
        qualifier = self.member('US', is_staff=True)
        ordinary = self.member('US')
        self.open_market('US', test_only=True)
        with override_settings(FREE_ACCESS_ENABLED=True, MAISON_SANDBOX_QUALIFIERS=frozenset({qualifier.email})):
            html = self.main(qualifier)
            self.assertIn('Founding member: ' + US_PRICE, html)
            self.assertIn('visible to your staff account alone', html)
            self.assertIn('"free_access": false', self.render(qualifier))
            other = self.main(ordinary)
            self.assertNotIn('USD', other)
            self.assertIn(STRINGS['free_pass_title'][0], other)
        with override_settings(FREE_ACCESS_ENABLED=True):  # not listed: the free page
            self.assertNotIn('USD', self.main(qualifier))

    def test_qualifier_can_declare_residence_while_free_access_is_on(self):
        qualifier = self.member(is_staff=True)
        with override_settings(FREE_ACCESS_ENABLED=True, MAISON_SANDBOX_QUALIFIERS=frozenset({qualifier.email})):
            html = self.main(qualifier)
        self.assertIn('Where do you live?', html)
        self.assertNotIn(STRINGS['free_pass_title'][0], html)

    def test_qualifier_checkout_page_keeps_payment_step(self):
        qualifier = self.member('US', is_staff=True)
        self.open_market('US', test_only=True)
        offer = Offer.objects.get(code='pass-us-month')
        order = Order.objects.create(user=qualifier, offer=offer, operation_id='00000000-0000-4000-8000-000000000902', request_sha256='1' * 64,
                                     status='created', currency='USD', total_minor=399, market='US', provider='paddle', test_only=True,
                                     offer_snapshot={'offer_version': offer.version, 'territory': 'US'}, expires_at=timezone.now())

        def page(user):
            request = RequestFactory().get(f'/en/checkout/{order.pk}/')
            request.user = user
            request.territory = 'US'
            request.resolver_match = SimpleNamespace(url_name='checkout')
            request.session = {}
            return checkout(request, locale='en', order_id=order.pk).content.decode()
        with override_settings(FREE_ACCESS_ENABLED=True, MAISON_SANDBOX_QUALIFIERS=frozenset({qualifier.email})):
            self.assertIn('"free_access": false', page(qualifier))
        with override_settings(FREE_ACCESS_ENABLED=True):
            self.assertIn('"free_access": true', page(qualifier))
