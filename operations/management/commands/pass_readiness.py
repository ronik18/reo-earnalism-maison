"""Pass switch-on readiness (design 2026-12-03 section 10.3 B3). Read-only.

  python manage.py pass_readiness [--json]

Assumptions live in contracts/pass-economics.json. Counts are events and members, not visitors.
"""
import json
import math
from datetime import date, timedelta
from pathlib import Path

from django.apps import apps
from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db.models import Count, Sum
from django.utils import timezone

from core.models import FunnelDailyCount

CONTRACT = settings.BASE_DIR / 'contracts/pass-economics.json'
CAPTION = 'Counts are events and members, not visitors. Anonymous visitors are not counted, so projections are conservative.'
CHOICES = ('audio', 'parts', 'both', 'neither')


def _number(data, path, *, allow_null=False, positive=False):
    value = data
    for key in path.split('.'):
        value = value.get(key) if isinstance(value, dict) else None
    if value is None and allow_null:
        return None
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value < 0 or (positive and value == 0):
        raise CommandError(f'pass-economics contract: {path} must be a {"positive" if positive else "non-negative"} number')
    return value


def load_economics(path=None):
    path = path or CONTRACT
    try:
        data = json.loads(path.read_text())
    except (OSError, ValueError) as exc:
        raise CommandError(f'pass-economics contract unreadable: {exc}') from None
    if not isinstance(data, dict):
        raise CommandError('pass-economics contract must be an object')
    out = {'monthly_burn_usd': _number(data, 'monthly_burn_usd', allow_null=True, positive=True),
           'usd_per_inr': _number(data, 'usd_per_inr', positive=True),
           'min_title_visits': _number(data, 'min_title_visits', positive=True),
           'burn_multiple': _number(data, 'burn_multiple', positive=True)}
    for region in ('india', 'west'):
        out[region] = {'conversion': _number(data, f'{region}.conversion'),
                       'net_monthly_per_payer_usd': _number(data, f'{region}.net_monthly_per_payer_usd')}
        if out[region]['conversion'] > 1:
            raise CommandError(f'pass-economics contract: {region}.conversion must be at most 1')
    return out


def interest_tally():
    """Choice tally from core.PassInterest (one row per member). All zero until that model exists."""
    tally = {**{c: 0 for c in CHOICES}, 'notify': 0}
    try:
        model = apps.get_model('core', 'PassInterest')
    except LookupError:
        return tally
    for row in model.objects.values('choice').annotate(n=Count('pk')):
        if row['choice'] in CHOICES:
            tally[row['choice']] = row['n']
    if any(f.name == 'notify' for f in model._meta.get_fields()):
        tally['notify'] = model.objects.filter(notify=True).count()
    return tally


class Command(BaseCommand):
    help = 'Report whether Pass switch-on conditions hold (read-only).'

    def add_arguments(self, parser):
        parser.add_argument('--json', action='store_true', dest='as_json')
        parser.add_argument('--economics', default=None, help='alternative economics file (tests)')

    def handle(self, *args, as_json, economics, **options):
        eco = load_economics(Path(economics) if economics else CONTRACT)
        report = self.report(eco, date.today(), timezone.now())
        if as_json:
            self.stdout.write(json.dumps(report, indent=2))
            return
        self.stdout.write(f"Title visits (30d): {report['title_visits_30d']}; active members (30d): {report['active_members_30d']}")
        for name, s in report['scenarios'].items():
            self.stdout.write(f"{name}: payers {s['projected_payers']:.1f}, net US${s['projected_net_usd']:.2f}/month, ratio to burn {s['ratio_to_burn']}")
        self.stdout.write('Interest: ' + ', '.join(f'{k} {v}' for k, v in report['interest'].items()))
        self.stdout.write(f"ready: {report['ready']}. {report['ready_note']}")
        self.stdout.write(CAPTION)

    def report(self, eco, today, now):
        visits = FunnelDailyCount.objects.filter(event='title_viewed', day__gt=today - timedelta(days=30), day__lte=today).aggregate(n=Sum('count'))['n'] or 0
        members = get_user_model().objects.filter(last_login__gte=now - timedelta(days=30), is_active=True, is_staff=False, is_superuser=False).count()
        burn = eco['monthly_burn_usd']
        scenarios = {}
        for name in ('india', 'west'):
            payers = members * eco[name]['conversion']
            net = payers * eco[name]['net_monthly_per_payer_usd']
            scenarios[name] = {'projected_payers': payers, 'projected_net_usd': net,
                               'ratio_to_burn': None if burn is None else net / burn}
        if visits == 0:
            ready, note = False, 'not ready: no data'
        elif burn is None:
            ready, note = False, 'burn unknown: owner to supply plan price and hosting cost'
        elif visits < eco['min_title_visits']:
            ready, note = False, f"not ready: {visits} title visits in 30 days, need {eco['min_title_visits']:g}"
        elif not scenarios['india']['projected_net_usd'] >= eco['burn_multiple'] * burn:
            ready, note = False, f"not ready: India projects {scenarios['india']['ratio_to_burn']:.2f} times burn, need {eco['burn_multiple']:g}"
        else:
            ready, note = True, f"ready: {visits} title visits and India projects {scenarios['india']['ratio_to_burn']:.2f} times burn"
        return {'title_visits_30d': visits, 'active_members_30d': members, 'scenarios': scenarios,
                'interest': interest_tally(), 'ready': ready, 'ready_note': note, 'caption': CAPTION}
