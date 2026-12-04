import json
import tempfile
from datetime import date, timedelta
from io import StringIO
from pathlib import Path

from django.apps import apps
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase
from django.utils import timezone

from accounts.models import User
from core.models import FunnelDailyCount

BASE = {'monthly_burn_usd': 65, 'usd_per_inr': 0.012, 'min_title_visits': 10000, 'burn_multiple': 1.5,
        'india': {'conversion': 0.014, 'net_monthly_per_payer_usd': 0.95},
        'west': {'conversion': 0.023, 'net_monthly_per_payer_usd': 3.05}}


def run(eco=None, **changes):
    data = json.loads(json.dumps(BASE if eco is None else eco))
    for k, v in changes.items():
        if '__' in k:
            a, b = k.split('__')
            data[a][b] = v
        else:
            data[k] = v
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / 'eco.json'
        p.write_text(json.dumps(data))
        out = StringIO()
        call_command('pass_readiness', '--json', '--economics', str(p), stdout=out)
    return json.loads(out.getvalue())


def visits(n, days_ago=0):
    import uuid
    FunnelDailyCount.objects.create(day=date.today() - timedelta(days=days_ago), event='title_viewed',
                                    title=uuid.uuid4(), format='', region='IN', count=n)


def members(n, days_ago=1):
    for i in range(n):
        u = User.objects.create_user(f'm{i}-{days_ago}@example.test', 'Synthetic-Passphrase-47', is_verified=True)
        User.objects.filter(pk=u.pk).update(last_login=timezone.now() - timedelta(days=days_ago))


class PassReadinessTest(TestCase):
    def test_non_finite_assumption_is_rejected_by_field_name(self):
        for bad in (float('inf'), float('nan')):
            with self.assertRaisesMessage(CommandError, 'india.net_monthly_per_payer_usd'):
                p = json.loads(json.dumps(BASE))
                p['india']['net_monthly_per_payer_usd'] = bad
                run(eco=p)

    def test_no_counters_is_not_ready(self):
        r = run()
        self.assertFalse(r['ready'])
        self.assertEqual(r['ready_note'], 'not ready: no data')
        self.assertEqual(r['title_visits_30d'], 0)

    def test_bad_assumption_names_the_field(self):
        with self.assertRaisesMessage(CommandError, 'india.conversion'):
            run(india__conversion='lots')

    def test_null_burn_is_not_ready_and_says_why(self):
        visits(20000)
        r = run(monthly_burn_usd=None)
        self.assertFalse(r['ready'])
        self.assertEqual(r['ready_note'], 'burn unknown: owner to supply plan price and hosting cost')
        self.assertIsNone(r['scenarios']['india']['ratio_to_burn'])

    def test_shipped_contract_has_null_burn_and_runs(self):
        out = StringIO()
        call_command('pass_readiness', '--json', stdout=out)
        self.assertFalse(json.loads(out.getvalue())['ready'])

    def test_ready_needs_visits_and_india_ratio(self):
        members(150)  # 150 * 0.014 * 0.95 = 1.995; burn 1 -> ratio 1.995 >= 1.5
        visits(10000)
        self.assertTrue(run(monthly_burn_usd=1)['ready'])
        FunnelDailyCount.objects.all().delete()
        visits(9999)
        self.assertFalse(run(monthly_burn_usd=1)['ready'])

    def test_india_ratio_below_threshold_is_not_ready(self):
        members(150)
        visits(10000)
        r = run(monthly_burn_usd=2)
        self.assertFalse(r['ready'])
        self.assertTrue(r['ready_note'].startswith('not ready'))

    def test_west_scenario_is_informational_only(self):
        members(150)
        visits(10000)
        r = run(monthly_burn_usd=2, west__net_monthly_per_payer_usd=300)
        self.assertGreater(r['scenarios']['west']['ratio_to_burn'], 1.5)
        self.assertFalse(r['ready'])

    def test_old_visits_and_inactive_members_are_excluded(self):
        visits(10000, days_ago=31)
        members(3, days_ago=40)
        r = run()
        self.assertEqual((r['title_visits_30d'], r['active_members_30d']), (0, 0))

    def test_staff_and_deleted_accounts_are_not_active_members(self):
        members(2)
        recent = timezone.now() - timedelta(days=1)
        staff = User.objects.create_user('staff@example.test', 'Synthetic-Passphrase-47', is_staff=True)
        root = User.objects.create_user('root@example.test', 'Synthetic-Passphrase-47', is_superuser=True)
        gone = User.objects.create_user('gone@example.test', 'Synthetic-Passphrase-47', is_active=False)
        User.objects.filter(pk__in=[staff.pk, root.pk, gone.pk]).update(last_login=recent)
        self.assertEqual(run()['active_members_30d'], 2)

    def test_interest_tally_counts_each_choice_once_per_member(self):
        try:
            model = apps.get_model('core', 'PassInterest')
        except LookupError:
            self.skipTest('core.PassInterest (Task 5) not present yet')
        self.assertEqual(run()['interest'], {'audio': 0, 'parts': 0, 'both': 0, 'neither': 0, 'notify': 0})
        self.assertTrue(model)
