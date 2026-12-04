"""Funnel report over the daily counters: per-title event totals and per-region totals for a window."""
from datetime import date, timedelta

from django.db.models import Sum

from .models import FunnelDailyCount


def report(*, days: int = 30) -> dict:
    since = date.today() - timedelta(days=days - 1)
    rows = FunnelDailyCount.objects.filter(day__gte=since, title__isnull=False)
    titles: dict[str, dict[str, int]] = {}
    for title, event, total in rows.values_list('title', 'event').annotate(total=Sum('count')):
        titles.setdefault(str(title), {})[event] = total
    regions = {r: t for r, t in FunnelDailyCount.objects.filter(day__gte=since, event='title_viewed')
               .values_list('region').annotate(total=Sum('count'))}
    return {'days': days, 'titles': titles, 'regions': regions}
