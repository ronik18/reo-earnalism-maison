import json
import uuid
from datetime import date, timedelta
from io import StringIO
from types import SimpleNamespace
from unittest import mock

from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase

from core.models import FunnelDailyCount


def put(title, event, count, days_ago=0, fmt=''):
    FunnelDailyCount.objects.create(day=date.today() - timedelta(days=days_ago), event=event, title=title,
                                    format=fmt, region='IN', count=count)


def title(visits, finished, days_ago=0):
    t = uuid.uuid4()
    if visits:
        put(t, 'title_viewed', visits, days_ago)
    if finished:
        put(t, 'preview_finished', finished, days_ago, 'read')
    return str(t)


def run(*args):
    out = StringIO()
    call_command('demand_gate', '--json', *args, stdout=out)
    return json.loads(out.getvalue())


class DemandGateTest(TestCase):
    def test_zero_median_finish_rate_qualifies_nothing(self):
        for _ in range(3):
            title(100, 0)
        report = run()
        self.assertEqual(report['median_finish_rate'], 0)
        self.assertFalse(any(t['qualifies'] for t in report['titles']))
        self.assertIn('no finishes', report['titles'][0]['reason'])

    def rows(self, report):
        return {r['title']: r for r in report['titles']}

    def test_title_with_100_visits_and_median_rate_qualifies(self):
        a, b, c, low = title(100, 50), title(200, 50), title(300, 30), title(100, 5)
        report = run()
        rows = self.rows(report)
        self.assertAlmostEqual(report['median_finish_rate'], 0.175)
        self.assertTrue(rows[a]['qualifies'])
        self.assertTrue(rows[b]['qualifies'])
        self.assertFalse(rows[c]['qualifies'])
        self.assertFalse(rows[low]['qualifies'])

    def test_under_100_visits_never_qualifies(self):
        for _ in range(3):
            title(100, 10)
        small = title(99, 99)
        self.assertFalse(self.rows(run())[small]['qualifies'])

    def test_fewer_than_three_titles_has_no_median_and_no_auto_qualify(self):
        title(500, 400)
        title(150, 100)
        report = run()
        self.assertIsNone(report['median_finish_rate'])
        self.assertTrue(report['titles'])
        for r in report['titles']:
            self.assertFalse(r['qualifies'])
        self.assertIn('no median: fewer than 3 titles with 100 visits', report['titles'][0]['reason'])

    def test_window_excludes_older_days(self):
        old = title(500, 100, days_ago=14)
        # The command reads date.today() itself. If midnight passed after the row was seeded, the row would be 15
        # days old and fall outside the 15-day window too, so the command's day is held at the day of seeding.
        seeded_on = FunnelDailyCount.objects.filter(title=old).first().day + timedelta(days=14)
        with mock.patch('operations.management.commands.demand_gate.date', SimpleNamespace(today=lambda: seeded_on)):
            self.assertNotIn(old, self.rows(run()))
            self.assertIn(old, self.rows(run('--days', '15')))

    def test_zero_visits_gives_null_rate_not_error(self):
        t = uuid.uuid4()
        put(t, 'preview_finished', 4, 0, 'read')
        row = self.rows(run())[str(t)]
        self.assertIsNone(row['finish_rate'])
        self.assertFalse(row['qualifies'])

    def test_empty_table_is_empty_report(self):
        self.assertEqual(run(), {'window_days': 14, 'median_finish_rate': None, 'titles': []})

    def test_json_output_is_valid_and_stable_order(self):
        ids = [title(100, 10), title(300, 10), title(100, 10)]
        order = [r['title'] for r in run()['titles']]
        low = sorted([ids[0], ids[2]])
        self.assertEqual(order, [ids[1]] + low)
        self.assertEqual(order, [r['title'] for r in run()['titles']])

    def test_bad_days_is_rejected(self):
        with self.assertRaises(CommandError):
            run('--days', '0')

    def test_bad_contract_names_the_field(self):
        from pathlib import Path
        import tempfile
        from unittest import mock
        from operations.management.commands import demand_gate
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / 'g.json'
            p.write_text('{"min_visits": "x", "min_titles_for_median": 3, "window_days": 14}')
            with mock.patch.object(demand_gate, 'CONTRACT', p), self.assertRaisesMessage(CommandError, 'min_visits'):
                run()


class DemandGateSlugTest(TestCase):
    def test_each_title_carries_its_edition_slug_for_plan_month(self):
        from library.models import Edition, Work
        work = Work.objects.create(slug='atithi', title='Atithi')
        edition = Edition.objects.create(work=work, slug='atithi', locale='en')
        put(edition.id, 'title_viewed', 100)
        stray = uuid.uuid4()
        put(stray, 'title_viewed', 50)
        rows = {r['title']: r for r in run()['titles']}
        self.assertEqual(rows[str(edition.id)]['slug'], 'atithi')
        self.assertIsNone(rows[str(stray)]['slug'])
