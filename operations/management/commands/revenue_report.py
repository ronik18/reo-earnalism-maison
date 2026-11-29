from datetime import date
from django.core.management.base import BaseCommand,CommandError
from django.db import transaction
from billing.models import ReinvestmentEntry
from billing.revenue import month_report,record_set_aside
from core.api import DomainError

class Command(BaseCommand):
    help='Print the monthly revenue report; optionally record the reinvestment set-aside.'
    def add_arguments(self,parser):
        parser.add_argument('--month',required=True,help='YYYY-MM')
        parser.add_argument('--record-set-aside',action='store_true')
        parser.add_argument('--update-set-aside',action='store_true',help='With --record-set-aside: change an existing row whose amount differs (audited).')
        parser.add_argument('--record-spend',type=int,metavar='AMOUNT_MINOR')
        parser.add_argument('--purpose',default='')
        parser.add_argument('--approved-by',help='approver email')
        parser.add_argument('--payback-due',help='YYYY-MM-DD')
        parser.add_argument('--currency',default='INR',help='With --record-spend: the set-aside currency the spend comes from (no conversion).')
    def handle(self,*args,**o):
        try: y,m=map(int,o['month'].split('-'));month=date(y,m,1)
        except ValueError: raise CommandError('--month must be YYYY-MM')
        if o['record_spend'] is not None:
            from django.contrib.auth import get_user_model
            from billing.revenue import record_spend
            user=get_user_model().objects.filter(email=o['approved_by']).first()
            try: payback=date.fromisoformat(o['payback_due']) if o['payback_due'] else None
            except ValueError: raise CommandError('--payback-due must be YYYY-MM-DD')
            try: record_spend(month,o['record_spend'],o['purpose'],user,payback,currency=o['currency'])
            except DomainError as e: raise CommandError(str(e))
        r=month_report(month);w=self.stdout.write
        w(f"Revenue report {month:%Y-%m} (minor units, one block per currency; never converted)")
        for cur,b in r['by_currency'].items():
            paddle=b['pass_basis']=='paddle_earnings'
            w(f"[{cur}]")
            for s,v in b['by_source'].items():
                label=('pass (Paddle earnings: net of tax and Paddle fee, less refunded earnings)' if paddle else 'pass (invoiced prepaid orders; refunds not deducted)') if s=='pass' else s
                w(f"{label:<12}{v:>14}")
            if b['estimated_refund_shares']:
                w(f"ESTIMATED refund earnings: {b['estimated_refund_shares']} refund(s), {b['estimated_refund_shares_minor']} {cur} (Paddle gave no payout totals; staff review)")
            w(f"{'total':<12}{b['total_minor']:>14}")
            w(f"{'set-aside (on Paddle earnings)' if paddle else 'set-aside (on invoiced figures)':<12}{b['set_aside_due_minor']:>14}")
        w(f"spends: {len(r['spends'])}")
        for s in r['overdue_paybacks']: w(f"OVERDUE payback: spend {s['id']} {s['amount_minor']} {s['currency']} due {s['payback_due']}")
        if o['record_set_aside']:
            # Every currency with a computed amount or an earlier row is recorded together, or none is.
            recorded={row.currency:row.amount_minor for row in ReinvestmentEntry.objects.filter(month=month,kind='set_aside')}
            try:
                with transaction.atomic():
                    for cur,b in r['by_currency'].items():
                        if b['set_aside_due_minor']==0 and cur not in recorded: continue
                        try: row,state=record_set_aside(month,b['set_aside_due_minor'],currency=cur,update=o['update_set_aside'])
                        except DomainError as e:
                            if e.code=='SET_ASIDE_DIFFERS': w(f"{cur} set-aside recorded: {recorded[cur]}; computed now: {b['set_aside_due_minor']}")
                            raise
                        w({'created':f"{cur} set-aside recorded",'unchanged':f"{cur} set-aside already recorded",'updated':f"{cur} set-aside updated to {row.amount_minor}"}[state])
            except DomainError as e: raise CommandError(str(e))
