"""Market resolution, the residence lock and the US/GB Pass plans (spec 3.1-3.3; preflight F1, F11, F15, F19)."""
import io
import uuid
from datetime import timedelta
from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.db import IntegrityError, transaction
from django.test import TestCase, override_settings
from django.utils import timezone
from accounts import residence
from accounts.models import BillingResidence
from core.api import DomainError
from core.models import AuditEvent
from . import founding, market_pass
from .markets import Market, resolve_market
from .models import Offer, Refund
from .subscription_models import BillingPlan, Subscription
from .testing import fixture_subscription, paid_order

TERRITORIES = ('IN', 'US', 'GB', 'SG', 'PH', 'TH')
PRICE_IDS = {code: 'pri_' + letter * 26 for code, letter in
             (('pass-us-month', 'a'), ('pass-us-year', 'b'), ('pass-gb-month', 'c'), ('pass-gb-year', 'd'))}
LIVE_PRICE_IDS = {code: 'pri_' + letter * 26 for code, letter in
                  (('pass-us-month', 'e'), ('pass-us-year', 'f'), ('pass-gb-month', 'g'), ('pass-gb-year', 'h'))}
SUB, CTM = 'sub_' + '1' * 26, 'ctm_' + '1' * 26


def member(email, country=None, **extra):
    user = get_user_model().objects.create_user(email, 'Local-Fixture-Password-47', is_verified=True, **extra)
    if country:
        BillingResidence.objects.create(user=user, country=country, edge_country=country, declared_at=timezone.now(),
                                        notice_version=settings.PRIVACY_NOTICE_VERSION)
    return user


@override_settings(MAISON_SERVICE_TERRITORIES=TERRITORIES, MAISON_PAID_MARKETS=('IN', 'US', 'GB'))
class MarketResolutionTests(TestCase):
    def test_resolve_market_table(self):
        self.assertEqual(resolve_market(member('in@example.test', 'IN'), 'IN'), Market('IN', 'razorpay', 'INR'))
        self.assertEqual(resolve_market(member('us@example.test', 'US'), 'US'), Market('US', 'paddle', 'USD'))
        self.assertEqual(resolve_market(member('gb@example.test', 'GB'), 'GB'), Market('GB', 'paddle', 'GBP'))

    def test_no_residence_resolves_none(self):
        self.assertIsNone(resolve_market(member('none@example.test'), 'US'))

    def test_unverified_or_inactive_member_resolves_none(self):
        unverified = member('unverified@example.test', 'US')
        get_user_model().objects.filter(pk=unverified.pk).update(is_verified=False)
        unverified.refresh_from_db()
        self.assertIsNone(resolve_market(unverified, 'US'))
        inactive = member('inactive@example.test', 'US')
        inactive.is_active = False
        self.assertIsNone(resolve_market(inactive, 'US'))

    def test_edge_mismatch_resolves_no_market(self):
        self.assertIsNone(resolve_market(member('traveller@example.test', 'US'), 'GB'))

    def test_other_active_regions_have_no_market(self):
        for code in ('SG', 'PH', 'TH'):
            self.assertIsNone(resolve_market(member(f'{code.lower()}@example.test', code), code), code)

    def test_paid_markets_setting_can_switch_a_market_off(self):
        user = member('off@example.test', 'US')
        with self.settings(MAISON_PAID_MARKETS=('IN',)):
            self.assertIsNone(resolve_market(user, 'US'))

    def test_market_outside_service_territories_resolves_none(self):
        user = member('closed@example.test', 'US')
        with self.settings(MAISON_SERVICE_TERRITORIES=('IN',)):
            self.assertIsNone(resolve_market(user, 'US'))


@override_settings(MAISON_SERVICE_TERRITORIES=TERRITORIES, PADDLE_ENV='sandbox', PADDLE_PRICE_IDS=PRICE_IDS)
class ResidenceLockTests(TestCase):
    def setUp(self):
        self.notice = settings.PRIVACY_NOTICE_VERSION
        self.user = member('locked@example.test')
        residence.declare(self.user, 'US', 'US', self.notice)

    def assert_locked(self):
        with self.assertRaises(DomainError) as error:
            residence.declare(self.user, 'GB', 'GB', self.notice)
        self.assertEqual((error.exception.code, error.exception.status), ('residence_locked', 409))
        with self.assertRaises(IntegrityError), transaction.atomic():
            BillingResidence.objects.filter(user=self.user).update(country='GB', edge_country='GB')
        with self.assertRaises(IntegrityError), transaction.atomic():
            BillingResidence.objects.filter(user=self.user).delete()
        self.assertEqual(BillingResidence.objects.get(user=self.user).country, 'US')

    def test_residence_locked_after_paid_order(self):
        paid_order(self.user)
        self.assert_locked()
        # Re-declaring the same country (for example after a notice revision) stays allowed.
        self.assertEqual(residence.declare(self.user, 'US', 'US', self.notice).version, 2)

    def test_residence_locked_by_active_paddle_subscription(self):
        staff = member('staff-lock@example.test', is_staff=True)
        plan = market_pass.ensure_market_plans(staff, 'US')['month']
        now = timezone.now()
        Subscription.objects.create(user=self.user, plan=plan, provider='paddle', market='US', provider_subscription_id=SUB,
                                    provider_customer_id=CTM, status='active', provider_status='active',
                                    current_period_start=now, current_period_end=now + timedelta(days=30))
        self.assert_locked()

    def test_residence_locked_by_past_due_subscription(self):
        subscription = fixture_subscription(self.user)
        residence.declare(self.user, 'GB', 'GB', self.notice)  # a pending agreement does not lock
        Subscription.objects.filter(pk=subscription.pk).update(status='past_due', provider_status='past_due')
        with self.assertRaises(DomainError) as error:
            residence.declare(self.user, 'US', 'US', self.notice)
        self.assertEqual(error.exception.code, 'residence_locked')

    def test_residence_locked_by_pending_refund_only_while_pending(self):
        order = paid_order(self.user)
        order.fulfillment_status = 'refunded'
        order.save(update_fields=['fulfillment_status'])
        refund = Refund.objects.create(payment=order.payments.get(), operation_id=uuid.uuid4(), proposed_amount_minor=order.total_minor,
                                       currency=order.currency, reason='Local fixture refund')
        self.assert_locked()
        Refund.objects.filter(pk=refund.pk).update(status='rejected')
        self.assertEqual(residence.declare(self.user, 'GB', 'GB', self.notice).country, 'GB')

    def test_unlocked_member_may_move_and_deactivated_account_may_drop_residence(self):
        self.assertEqual(residence.declare(self.user, 'GB', 'GB', self.notice).country, 'GB')
        paid_order(self.user)
        get_user_model().objects.filter(pk=self.user.pk).update(is_active=False)
        BillingResidence.objects.filter(user=self.user).delete()
        self.assertFalse(BillingResidence.objects.filter(user=self.user).exists())


@override_settings(PADDLE_ENV='sandbox', PADDLE_PRICE_IDS=PRICE_IDS)
class MarketPlanTests(TestCase):
    def setUp(self):
        self.staff = member('staff-market@example.test', is_staff=True)

    def test_market_plans_created_inactive_with_configured_price_ids(self):
        expected = {('US', 'month'): 399, ('US', 'year'): 3900, ('GB', 'month'): 349, ('GB', 'year'): 3400}
        for market, currency in (('US', 'USD'), ('GB', 'GBP')):
            plans = market_pass.ensure_market_plans(self.staff, market)
            self.assertEqual(set(plans), {'month', 'year'})
            for unit, plan in plans.items():
                o = plan.offer
                code = f'pass-{market.lower()}-{unit}'
                self.assertEqual(o.code, code)
                self.assertEqual(o.price_minor, expected[(market, unit)])
                self.assertEqual(plan.provider_plan_id, PRICE_IDS[code])
                self.assertTrue(plan.provider_plan_id.startswith('pri_'))
                self.assertEqual((plan.provider, plan.interval_unit), ('paddle', unit))
                self.assertEqual((o.approved, o.active, o.test_only), (False, False, True))
                self.assertEqual((o.kind, o.market, o.provider, o.currency, o.formats), ('pass_subscription', market, 'paddle', currency, ['audio', 'reader']))
                self.assertEqual(o.terms_version, f'pass-{market.lower()}-v1')
                self.assertEqual(o.duration_seconds, 2592000 if unit == 'month' else 31536000)
                # Owner answer O2: the same "Founding member" label as India's plans.
                self.assertEqual(o.name, founding.SPECS[unit]['name'])
                self.assertIn('founding member', o.name)
            again = market_pass.ensure_market_plans(self.staff, market)
            self.assertEqual({k: p.pk for k, p in again.items()}, {k: p.pk for k, p in plans.items()})
        self.assertEqual(BillingPlan.objects.count(), 4)
        self.assertEqual(AuditEvent.objects.filter(action='billing.market_plans_created').count(), 2)

    def test_live_environment_creates_a_new_live_version(self):
        sandbox = market_pass.ensure_market_plans(self.staff, 'US')
        with self.settings(PADDLE_ENV='live', PADDLE_PRICE_IDS=LIVE_PRICE_IDS):
            live = market_pass.ensure_market_plans(self.staff, 'US')
        for unit in ('month', 'year'):
            self.assertEqual((live[unit].offer.version, live[unit].offer.test_only), (2, False))
            self.assertEqual(live[unit].provider_plan_id, LIVE_PRICE_IDS[f'pass-us-{unit}'])
            self.assertEqual(Offer.objects.get(pk=sandbox[unit].offer_id).version, 1)

    def test_missing_price_id_refuses(self):
        for configured in ({}, {**PRICE_IDS, 'pass-us-year': 'price-not-paddle'}):
            with self.settings(PADDLE_PRICE_IDS=configured):
                with self.assertRaises(DomainError) as error:
                    market_pass.ensure_market_plans(self.staff, 'US')
                self.assertEqual(error.exception.code, 'PADDLE_PRICE_ID_MISSING')
        self.assertFalse(Offer.objects.exists())

    def test_reused_price_id_for_a_new_version_refuses(self):
        market_pass.ensure_market_plans(self.staff, 'US')
        with self.settings(PADDLE_ENV='live'):
            with self.assertRaises(DomainError) as error:
                market_pass.ensure_market_plans(self.staff, 'US')
        self.assertEqual(error.exception.code, 'PADDLE_PRICE_ID_IN_USE')
        self.assertEqual(Offer.objects.count(), 2)

    def test_staff_actor_required_and_india_is_not_a_paddle_market(self):
        with self.assertRaises(DomainError):
            market_pass.ensure_market_plans(member('plain-market@example.test'), 'US')
        with self.assertRaises(DomainError) as error:
            market_pass.ensure_market_plans(self.staff, 'IN')
        self.assertEqual(error.exception.code, 'MARKET_UNKNOWN')
        self.assertFalse(Offer.objects.exists())

    def test_activation_needs_merchant_approval(self):
        plans = market_pass.ensure_market_plans(self.staff, 'US')
        self.assertEqual(market_pass.market_prices('US'), {'month': 399, 'year': 3900})
        self.assertIsNone(market_pass.market_prices('GB'))
        with self.assertRaises(DomainError) as error:
            market_pass.activate_market_plans(self.staff, 'US')
        self.assertEqual(error.exception.code, 'MARKET_MERCHANT_UNAPPROVED')
        BillingPlan.objects.filter(pk=plans['month'].pk).update(merchant_approved_at=timezone.now())
        with self.assertRaises(DomainError) as error:
            market_pass.activate_market_plans(self.staff, 'US')
        self.assertEqual(error.exception.code, 'MARKET_MERCHANT_UNAPPROVED')
        self.assertFalse(Offer.objects.filter(active=True).exists())
        BillingPlan.objects.update(merchant_approved_at=timezone.now())
        market_pass.activate_market_plans(self.staff, 'US')
        self.assertEqual(Offer.objects.filter(active=True, approved=True, market='US').count(), 2)
        self.assertFalse(market_pass.market_plans_open('US'))  # sandbox versions are test_only
        self.assertTrue(market_pass.market_plans_open('US', include_test=True))
        self.assertFalse(market_pass.market_plans_open('GB', include_test=True))
        self.assertEqual(AuditEvent.objects.filter(action='billing.market_plans_activated').count(), 1)

    def test_activation_refuses_plans_of_another_environment(self):
        market_pass.ensure_market_plans(self.staff, 'US')
        BillingPlan.objects.update(merchant_approved_at=timezone.now())
        with self.settings(PADDLE_ENV='live', PADDLE_PRICE_IDS=LIVE_PRICE_IDS):
            with self.assertRaises(DomainError) as error:
                market_pass.activate_market_plans(self.staff, 'US')
        self.assertEqual(error.exception.code, 'MARKET_PLAN_STALE')

    def test_merchant_approval_needs_live_approved_paddle_and_live_versions(self):
        market_pass.ensure_market_plans(self.staff, 'US')
        with self.assertRaises(DomainError) as error:
            market_pass.approve_market_merchant(self.staff, 'US')
        self.assertEqual(error.exception.code, 'provider_not_live')
        with self.settings(PADDLE_ENABLED=True, PADDLE_ENV='live', PADDLE_LIVE_APPROVED=True, PADDLE_PRICE_IDS=LIVE_PRICE_IDS):
            with self.assertRaises(DomainError) as error:
                market_pass.approve_market_merchant(self.staff, 'US')
            self.assertEqual(error.exception.code, 'MARKET_PLAN_STALE')
            market_pass.ensure_market_plans(self.staff, 'US')
            market_pass.approve_market_merchant(self.staff, 'US')
            market_pass.activate_market_plans(self.staff, 'US')
            self.assertTrue(market_pass.market_plans_open('US'))
        self.assertEqual(AuditEvent.objects.filter(action='billing.market_merchant_approved').count(), 1)

    def test_command_ensure_and_status(self):
        out = io.StringIO()
        call_command('market_pass', 'ensure', '--market', 'GB', '--by', self.staff.email, stdout=out)
        call_command('market_pass', 'status', '--market', 'GB', stdout=out)
        self.assertIn('pass-gb-month v1', out.getvalue())
        self.assertIn('GBP 3400', out.getvalue())


class FoundingOfferVersionTests(TestCase):
    def test_founding_member_keeps_first_offer_version(self):
        staff = member('staff-offer@example.test', is_staff=True)
        v1 = founding.ensure_founding_plans(staff)['month'].offer
        Offer.objects.filter(code__startswith='founding-pass-').update(approved=True, active=True)
        founder = member('founder@example.test')
        paid_order(founder, offer=Offer.objects.get(pk=v1.pk))
        v2 = Offer.objects.create(code='founding-pass-month', version=2, name=v1.name, kind='one_time_pass', formats=['audio', 'reader'],
                                  price_minor=12900, currency='INR', duration_seconds=2592000, terms_version='founding-pass-v1',
                                  approved=True, active=True)
        self.assertEqual(founding.offer_for(founder, 'month').price_minor, 9900)
        self.assertEqual(founding.offer_for(member('newcomer@example.test'), 'month').price_minor, 12900)
        Offer.objects.filter(pk=v1.pk).update(active=False)
        self.assertEqual(founding.offer_for(founder, 'month').pk, v2.pk)

    def test_draft_newer_version_does_not_block_newcomers(self):
        """Task 4 carry: offer_for returns the newest APPROVED version; a newer draft never displaces it."""
        staff = member('staff-draft@example.test', is_staff=True)
        v1 = founding.ensure_founding_plans(staff)['month'].offer
        Offer.objects.filter(code__startswith='founding-pass-').update(approved=True, active=True)
        draft = Offer.objects.create(code='founding-pass-month', version=2, name=v1.name, kind='one_time_pass', formats=['audio', 'reader'],
                                     price_minor=12900, currency='INR', duration_seconds=2592000, terms_version='founding-pass-v1',
                                     approved=False, active=False)
        newcomer = member('draft-newcomer@example.test')
        self.assertEqual(founding.offer_for(newcomer, 'month').pk, v1.pk)
        Offer.objects.filter(pk=draft.pk).update(approved=True, active=True)
        self.assertEqual(founding.offer_for(newcomer, 'month').pk, draft.pk)

    def test_unknown_unit_and_missing_offer(self):
        user = member('nobody@example.test')
        with self.assertRaises(DomainError) as error:
            founding.offer_for(user, 'week')
        self.assertEqual(error.exception.code, 'validation_error')
        with self.assertRaises(DomainError) as error:
            founding.offer_for(user, 'month')
        self.assertEqual(error.exception.code, 'FOUNDING_PLAN_MISSING')
