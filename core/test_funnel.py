import threading
import uuid
from datetime import date

from django.db import IntegrityError, connection, transaction
from django.test import SimpleTestCase, TestCase, TransactionTestCase

from core.api import DomainError
from core.funnel import CLIENT_EVENTS, EVENTS, FunnelEvent, record, validate_batch
from core.models import FunnelDailyCount

T1 = str(uuid.UUID('9f1c2a3e-5b4d-4c6e-8a7b-1d2e3f4a5b6c'))
DAY = date(2026, 12, 3)

ROWS = [
    {'event': 'title_viewed', 'title': T1},
    {'event': 'preview_started', 'title': T1, 'format': 'read'},
    {'event': 'preview_started', 'title': T1, 'format': 'listen'},
    {'event': 'chapter_started', 'title': T1, 'format': 'read'},
    {'event': 'preview_finished', 'title': T1, 'format': 'read'},
    {'event': 'chapter_finished', 'title': T1, 'format': 'read'},
    {'event': 'format_switched', 'title': T1, 'format': 'listen'},
    {'event': 'format_switched', 'title': T1, 'format': 'watch'},
    {'event': 'play_mode_changed', 'title': T1, 'format': 'watch'},
]


class ValidateBatchTest(TestCase):
    def reject(self, data):
        with self.assertRaises(DomainError) as cm:
            validate_batch(data)
        self.assertEqual((cm.exception.code, cm.exception.status), ('validation_error', 422))

    def test_every_client_event_with_allowed_fields_validates(self):
        events = validate_batch({'events': ROWS})
        self.assertEqual(len(events), len(ROWS))
        self.assertEqual({e.event for e in events}, CLIENT_EVENTS)
        self.assertEqual(events[0], FunnelEvent('title_viewed', uuid.UUID(T1), ''))

    def test_event_sets(self):
        self.assertNotIn('auth_completed', CLIENT_EVENTS)
        self.assertEqual(EVENTS, CLIENT_EVENTS | {'pass_prompt_shown', 'pass_prompt_answered', 'auth_completed'})
        self.assertNotIn('pass_prompt_shown', CLIENT_EVENTS)

    def test_unknown_event_rejected(self):
        self.reject({'events': [{'event': 'carousel_card_viewed'}]})

    def test_extra_field_rejected(self):
        for extra in ('user_id', 'url', 'ua', 'card'):
            with self.subTest(extra=extra):
                self.reject({'events': [{'event': 'title_viewed', 'title': T1, extra: 'x'}]})

    def test_auth_completed_rejected_from_client(self):
        self.reject({'events': [{'event': 'auth_completed', 'title': T1}]})

    def test_title_must_be_uuid4(self):
        for bad in ('not-a-uuid', str(uuid.UUID(int=1)), str(uuid.uuid1()), 5, None):
            with self.subTest(bad=bad):
                self.reject({'events': [{'event': 'title_viewed', 'title': bad}]})

    def test_title_must_be_lowercase_canonical(self):
        # The contract pattern is lowercase hyphenated; an uppercase or unhyphenated spelling is not the same string.
        for bad in (T1.upper(), T1.replace('-', ''), '{' + T1 + '}', 'urn:uuid:' + T1):
            with self.subTest(bad=bad):
                self.reject({'events': [{'event': 'title_viewed', 'title': bad}]})

    def test_format_wrong_for_event_rejected(self):
        self.reject({'events': [{'event': 'format_switched', 'title': T1, 'format': 'read'}]})
        self.reject({'events': [{'event': 'title_viewed', 'title': T1, 'format': 'read'}]})
        self.reject({'events': [{'event': 'preview_started', 'title': T1, 'format': 'watch'}]})
        self.reject({'events': [{'event': 'chapter_started', 'title': T1, 'format': 'listen'}]})
        self.reject({'events': [{'event': 'chapter_started', 'title': T1}]})

    def test_missing_title_rejected(self):
        self.reject({'events': [{'event': 'title_viewed'}]})

    def test_batch_size_and_shape(self):
        self.reject({'events': [ROWS[0]] * 21})
        self.reject({'events': []})
        self.reject({})
        self.reject([])
        self.reject({'events': [ROWS[0]], 'extra': 1})
        self.assertEqual(len(validate_batch({'events': [ROWS[0]] * 20})), 20)

    def test_one_bad_event_rejects_the_batch(self):
        self.reject({'events': [ROWS[0], {'event': 'nope'}]})


class RecordTest(TestCase):
    def test_record_sums_duplicates_in_one_batch(self):
        events = validate_batch({'events': [ROWS[0], ROWS[0], ROWS[1]]})
        self.assertEqual(record(events, region='IN', day=DAY), 2)
        row = FunnelDailyCount.objects.get(event='title_viewed')
        self.assertEqual((row.count, row.region, row.day), (2, 'IN', DAY))

    def test_record_increments_existing_row_with_null_title(self):
        e = FunnelEvent('auth_completed', None, '')
        record([e], region='IN', day=DAY)
        record([e, e], region='IN', day=DAY)
        self.assertEqual(FunnelDailyCount.objects.get(event='auth_completed').count, 3)

    def test_other_region_or_day_is_a_new_row(self):
        e = FunnelEvent('auth_completed', None, '')
        record([e], region='IN', day=DAY)
        record([e], region='US', day=DAY)
        record([e], region='IN', day=date(2026, 12, 4))
        self.assertEqual(FunnelDailyCount.objects.count(), 3)

    def test_empty_list_touches_nothing(self):
        self.assertEqual(record([], region='IN', day=DAY), 0)

    def test_db_check_rejects_row_with_wrong_fields(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            FunnelDailyCount.objects.create(day=DAY, event='title_viewed', title=uuid.UUID(T1), format='read', region='IN', count=1)

    def test_db_check_rejects_bad_region_and_zero_count(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            FunnelDailyCount.objects.create(day=DAY, event='auth_completed', title=None, format='', region='in', count=1)
        with self.assertRaises(IntegrityError), transaction.atomic():
            FunnelDailyCount.objects.create(day=DAY, event='auth_completed', title=None, format='', region='IN', count=0)

    def test_unique_treats_null_title_as_equal(self):
        FunnelDailyCount.objects.create(day=DAY, event='auth_completed', title=None, format='', region='IN', count=1)
        with self.assertRaises(IntegrityError), transaction.atomic():
            FunnelDailyCount.objects.create(day=DAY, event='auth_completed', title=None, format='', region='IN', count=1)

    def test_model_has_no_personal_columns(self):
        self.assertEqual({f.name for f in FunnelDailyCount._meta.fields},
                         {'id', 'day', 'event', 'title', 'format', 'region', 'count'})


class ConcurrentRecordTest(TransactionTestCase):
    def test_concurrent_increments_are_not_lost(self):
        e = FunnelEvent('auth_completed', None, '')

        def work():
            try:
                for _ in range(25):
                    record([e], region='IN', day=DAY)
            finally:
                connection.close()

        threads = [threading.Thread(target=work) for _ in range(8)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        self.assertEqual(FunnelDailyCount.objects.get(event='auth_completed').count, 200)


class AttributionTests(SimpleTestCase):
    T = "20000000-0000-4000-8000-000000000001"

    def attr(self, path):
        from core.funnel import attribution_from_path
        return attribution_from_path(path)

    def test_title_page_has_title_without_format(self):
        self.assertEqual(self.attr(f"/en/titles/{self.T}/"), (uuid.UUID(self.T), ""))

    def test_read_and_unit_paths_map_to_read(self):
        self.assertEqual(self.attr(f"/bn/read/{self.T}/")[1], "read")
        self.assertEqual(self.attr(f"/en/read/{self.T}/20000000-0000-4000-8000-0000000000aa/")[1], "read")

    def test_listen_and_play_map_to_listen_and_film_to_watch(self):
        self.assertEqual(self.attr(f"/en/listen/{self.T}/")[1], "listen")
        self.assertEqual(self.attr(f"/en/play/{self.T}/")[1], "listen")
        self.assertEqual(self.attr(f"/en/play/{self.T}/?mode=film")[1], "watch")

    def test_other_or_malformed_paths_give_nothing(self):
        for path in ("/", "/en/explore/", "/en/titles/not-a-uuid/", None, "", "//evil.example/"):
            self.assertEqual(self.attr(path), (None, ""), path)


class PublicUuidTests(SimpleTestCase):
    """api.public_uuid backs every id and Idempotency-Key; the contract pattern is lowercase hyphenated v4."""

    def test_only_the_lowercase_canonical_spelling_is_accepted(self):
        from core.api import public_uuid
        self.assertEqual(public_uuid(T1), uuid.UUID(T1))
        self.assertEqual(public_uuid(uuid.UUID(T1)), uuid.UUID(T1))
        for bad in (T1.upper(), T1.replace('-', ''), '{' + T1 + '}'):
            with self.subTest(bad=bad), self.assertRaises(DomainError):
                public_uuid(bad)
