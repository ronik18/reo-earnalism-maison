"""Funnel configuration: paused regions and the beacon route's security-log privacy."""
import json
import uuid
from types import SimpleNamespace

from django.core.exceptions import ImproperlyConfigured
from django.http import HttpResponse
from django.test import RequestFactory, SimpleTestCase

from config.territories import parse_paused_territories
from operations.security_events import request_event

SERVICE = ('IN', 'US', 'GB')


class PausedTerritoriesTest(SimpleTestCase):
    def test_paused_default_is_gb(self):
        self.assertEqual(parse_paused_territories(None, SERVICE), ('GB',))

    def test_default_gb_is_ignored_when_gb_is_not_a_service_territory(self):
        self.assertEqual(parse_paused_territories(None, ('IN',)), ())

    def test_paused_empty_string_pauses_none(self):
        self.assertEqual(parse_paused_territories('', SERVICE), ())

    def test_explicit_codes_are_normalised_and_deduplicated(self):
        self.assertEqual(parse_paused_territories(' gb, us ,GB', SERVICE), ('GB', 'US'))

    def test_paused_code_outside_service_territories_is_improperly_configured(self):
        with self.assertRaises(ImproperlyConfigured):
            parse_paused_territories('SG', SERVICE)
        with self.assertRaises(ImproperlyConfigured):
            parse_paused_territories('G', SERVICE)

    def test_setting_is_a_tuple_of_service_territories(self):
        from django.conf import settings
        self.assertIsInstance(settings.MAISON_FUNNEL_PAUSED_TERRITORIES, tuple)
        self.assertLessEqual(set(settings.MAISON_FUNNEL_PAUSED_TERRITORIES), set(settings.MAISON_SERVICE_TERRITORIES))


class BeaconRouteTest(SimpleTestCase):
    def request(self, route):
        request = RequestFactory().post('/x')
        request.request_id = str(uuid.uuid4())
        request.territory = 'IN'
        request.trusted_client_ip = '203.0.113.10'
        request.resolver_match = SimpleNamespace(route=route)
        request._cached_user = SimpleNamespace(is_authenticated=True, public_id=uuid.uuid4())
        return request

    def test_funnel_route_security_event_has_no_actor_but_keeps_source_ip(self):
        event = request_event(self.request('api/v1/funnel/events'), HttpResponse(status=204), 3)
        self.assertIsNone(event['actor_id'])
        self.assertEqual(event['source_ip'], '203.0.113.10')
        self.assertNotIn('title', json.dumps(event))

    def test_other_routes_keep_actor_id(self):
        event = request_event(self.request('api/v1/session'), HttpResponse(status=200), 3)
        self.assertRegex(event['actor_id'], r'^[a-f0-9-]{36}$')
