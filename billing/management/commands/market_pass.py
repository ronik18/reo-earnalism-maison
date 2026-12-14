"""US and GB Pass plans (Paddle).

  python manage.py market_pass ensure --market US|GB --by <staff email>
  python manage.py market_pass status --market US|GB
  python manage.py market_pass approve-merchant --market US|GB --by <staff email>   (live Paddle only)
  python manage.py market_pass activate --market US|GB --by <staff email>
"""
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError

from billing import market_pass
from billing.subscription_models import BillingPlan
from core.api import DomainError


class Command(BaseCommand):
    help = 'Create, inspect or activate the US/GB Pass plans (audited).'

    def add_arguments(self, parser):
        parser.add_argument('action', choices=['ensure', 'status', 'approve-merchant', 'activate'])
        parser.add_argument('--market', required=True, choices=['US', 'GB'])
        parser.add_argument('--by')

    def handle(self, *args, action, market, by, **options):
        if action == 'status':
            codes = list(market_pass.market_specs(market))
            for plan in BillingPlan.objects.filter(offer__code__in=codes).select_related('offer').order_by('offer__code', 'offer__version'):
                o = plan.offer
                self.stdout.write(f'{o.code} v{o.version}\t{o.currency} {o.price_minor}\tprice={plan.provider_plan_id}\ttest_only={o.test_only}'
                                  f'\tapproved={o.approved}\tactive={o.active}\tmerchant_approved={bool(plan.merchant_approved_at)}')
            self.stdout.write(f'open: {market_pass.market_plans_open(market)}')
            return
        actor = get_user_model().objects.filter(email=(by or '').strip().casefold(), is_staff=True, is_active=True, is_verified=True).first()
        if not actor:
            raise CommandError('--by must be an active, verified staff account')
        try:
            if action == 'ensure':
                plans = market_pass.ensure_market_plans(actor, market)
                self.stdout.write(f'{market} Pass plans ready: ' + ', '.join(f'{p.offer.code} v{p.offer.version}' for p in plans.values()))
            elif action == 'approve-merchant':
                market_pass.approve_market_merchant(actor, market)
                self.stdout.write(f'{market} Pass plans merchant-approved')
            else:
                market_pass.activate_market_plans(actor, market)
                self.stdout.write(f'{market} Pass plans activated')
        except DomainError as error:
            raise CommandError(f'{error.code}: {error.message}')
