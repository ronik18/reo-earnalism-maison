"""Staff funnel report: aggregate counters only, staff gate, windowed by day."""
import uuid
from datetime import date, timedelta

from django.test import TestCase, override_settings

from accounts.models import User
from core.funnel_report import report
from core.models import FunnelDailyCount

T = uuid.UUID("20000000-0000-4000-8000-000000000001")


def row(event, count, *, day=None, fmt="", region="IN", title=T):
    FunnelDailyCount.objects.create(day=day or date.today(), event=event, title=title, format=fmt, region=region, count=count)


class ReportTests(TestCase):
    def test_sums_per_title_and_event_inside_window(self):
        row("title_viewed", 10)
        row("title_viewed", 5, region="US")
        row("preview_started", 4, fmt="listen")
        row("title_viewed", 99, day=date.today() - timedelta(days=40))
        data = report(days=30)
        self.assertEqual(data["titles"][str(T)]["title_viewed"], 15)
        self.assertEqual(data["titles"][str(T)]["preview_started"], 4)

    def test_regions_total(self):
        row("title_viewed", 10)
        row("title_viewed", 5, region="US")
        self.assertEqual(data := report(days=30)["regions"], {"IN": 10, "US": 5})

    def test_empty_report_is_empty_not_error(self):
        self.assertEqual(report(days=30), {"days": 30, "titles": {}, "regions": {}})


@override_settings(STAFF_MFA_REQUIRED=False)
class ReportViewTests(TestCase):
    def test_anonymous_is_redirected_to_login(self):
        r = self.client.get("/admin/funnel/")
        self.assertEqual(r.status_code, 302)

    def test_staff_sees_counts(self):
        from django.conf import settings
        from accounts.test_security_p1 import CHOICE
        row("title_viewed", 7)
        User.objects.create_superuser("s@example.com", "Regression-Password-Choice-47")
        self.client.get("/admin/login/")
        token = self.client.cookies[settings.CSRF_COOKIE_NAME].value
        self.client.post("/admin/login/", {"username": "s@example.com", "password": "Regression-Password-Choice-47", "next": "/admin/", **CHOICE}, HTTP_X_CSRFTOKEN=token)
        r = self.client.get("/admin/funnel/")
        self.assertEqual((r.status_code, r.get("Location")), (200, None))
        self.assertContains(r, "title_viewed")
        self.assertContains(r, ">7<")
