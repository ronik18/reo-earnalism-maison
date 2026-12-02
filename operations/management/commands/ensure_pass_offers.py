"""Create the Pass offers (draft only) with an audit actor chosen by numeric user id, so no email travels in a job command line.

  python manage.py ensure_pass_offers founding --actor-id N        India founding plans (INR 99/999), inactive and unapproved
  python manage.py ensure_pass_offers market --market US|GB --actor-id N   (needs PADDLE_PRICE_IDS configured)
  python manage.py ensure_pass_offers status

Nothing here approves, activates or charges: activation still needs the owner and live merchant approval (billing.founding,
billing.market_pass). The actor must be an active, verified staff account, as the billing helpers require.
"""
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError

from billing import founding, market_pass
from billing.models import Offer
from core.api import DomainError


class Command(BaseCommand):
    help = 'Create or list the draft Pass offers (audited; never approves or activates).'

    def add_arguments(self, parser):
        parser.add_argument('action', choices=['founding', 'market', 'status'])
        parser.add_argument('--actor-id', type=int)
        parser.add_argument('--market', choices=['US', 'GB'])

    def handle(self, *args, action, actor_id, market, **options):
        if action == 'status':
            for o in Offer.objects.order_by('code', 'version'):
                self.stdout.write(f'{o.code} v{o.version}\t{o.currency} {o.price_minor}\tapproved={o.approved}\tactive={o.active}\ttest_only={o.test_only}')
            self.stdout.write(f'offers: {Offer.objects.count()}')
            return
        actor = get_user_model().objects.filter(pk=actor_id, is_staff=True, is_active=True, is_verified=True).first() if actor_id else None
        if not actor:
            raise CommandError('--actor-id must be an active, verified staff account')
        try:
            if action == 'founding':
                plans = founding.ensure_founding_plans(actor)
            else:
                if not market:
                    raise CommandError('--market US or GB is required')
                plans = market_pass.ensure_market_plans(actor, market)
        except DomainError as error:
            raise CommandError(f'{error.code}: {error.message}')
        for key, plan in plans.items():
            o = plan.offer
            self.stdout.write(f'{o.code} v{o.version}\t{o.currency} {o.price_minor}\tapproved={o.approved}\tactive={o.active}\ttest_only={o.test_only}')
