"""Film-tier demand gate (design 2026-12-03, A2). Read-only.

  python manage.py demand_gate [--days 14] [--json]

A title qualifies for the film tier when it has at least min_visits title views in the window and its
preview finish rate is at or above the median over titles that meet min_visits. With fewer than
min_titles_for_median such titles there is no median and nothing qualifies. Thresholds: contracts/demand-gate.json.
"""
import json
import statistics
import uuid
from datetime import date, timedelta

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db.models import Sum

from core.models import FunnelDailyCount

CONTRACT = settings.BASE_DIR / 'contracts/demand-gate.json'


def load_contract(path=None):
    path = path or CONTRACT
    try:
        data = json.loads(path.read_text())
    except (OSError, ValueError) as exc:
        raise CommandError(f'demand-gate contract unreadable: {exc}') from None
    for field in ('min_visits', 'min_titles_for_median', 'window_days'):
        value = data.get(field) if isinstance(data, dict) else None
        if isinstance(value, bool) or not isinstance(value, int) or value < 1:
            raise CommandError(f'demand-gate contract: {field} must be a positive integer')
    return data


class Command(BaseCommand):
    help = 'Report which titles pass the film-tier demand gate (read-only).'

    def add_arguments(self, parser):
        parser.add_argument('--days', type=int, default=None)
        parser.add_argument('--json', action='store_true', dest='as_json')

    def handle(self, *args, days, as_json, **options):
        contract = load_contract()
        days = contract['window_days'] if days is None else days
        if not 1 <= days <= 365:
            raise CommandError('--days must be between 1 and 365')
        report = self.report(contract, days, date.today())
        if as_json:
            self.stdout.write(json.dumps(report, indent=2))
            return
        median = report['median_finish_rate']
        self.stdout.write(f"Demand gate, last {days} days. Median finish rate: {'none' if median is None else f'{median:.3f}'}")
        for row in report['titles']:
            rate = 'n/a' if row['finish_rate'] is None else f"{row['finish_rate']:.3f}"
            self.stdout.write(f"{row['title']}\t{row['visits']}\t{row['previews_finished']}\t{rate}\t{'QUALIFIES' if row['qualifies'] else 'no'}\t{row['reason']}")
        if not report['titles']:
            self.stdout.write('No title counters in the window.')

    def report(self, contract, days, today):
        minimum, min_titles = contract['min_visits'], contract['min_titles_for_median']
        rows = (FunnelDailyCount.objects.filter(day__gt=today - timedelta(days=days), day__lte=today,
                                                title__isnull=False, event__in=['title_viewed', 'preview_finished'])
                .values('title', 'event').annotate(n=Sum('count')))
        totals = {}
        for row in rows:
            entry = totals.setdefault(row['title'], {'title': str(row['title']), 'visits': 0, 'previews_finished': 0})
            entry['visits' if row['event'] == 'title_viewed' else 'previews_finished'] = int(row['n'])
        titles = list(totals.values())
        # eav plan-month keys titles by slug, so each row also carries its edition slug (null for an unknown edition).
        from library.models import Edition
        slugs = dict(Edition.objects.filter(pk__in=list(totals)).values_list('pk', 'slug'))
        for t in titles:
            t['slug'] = slugs.get(uuid.UUID(t['title']))
        for t in titles:
            t['finish_rate'] = t['previews_finished'] / t['visits'] if t['visits'] else None
        eligible = [t['finish_rate'] for t in titles if t['visits'] >= minimum]
        median = statistics.median(eligible) if len(eligible) >= min_titles else None
        for t in titles:
            if t['visits'] < minimum:
                t['qualifies'], t['reason'] = False, f'under {minimum} visits'
            elif median is None:
                t['qualifies'], t['reason'] = False, f'no median: fewer than {min_titles} titles with {minimum} visits'
            elif not t['finish_rate']:
                t['qualifies'], t['reason'] = False, 'no finishes: nothing to compare with the median'
            elif t['finish_rate'] >= median:
                t['qualifies'], t['reason'] = True, 'finish rate at or above median'
            else:
                t['qualifies'], t['reason'] = False, 'finish rate below median'
        titles.sort(key=lambda t: (-t['visits'], t['title']))
        return {'window_days': days, 'median_finish_rate': median, 'titles': titles}
