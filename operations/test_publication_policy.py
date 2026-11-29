"""Active publication = the six launch territories.

Owner amendment 22 Nov 2026 set nine launch territories; the owner decision of
29 Nov 2026 deferred BR, MY and ID, leaving IN, US, GB, SG, PH and TH.
"""
import json
from django.conf import settings
from django.test import SimpleTestCase

LAUNCH = ('IN', 'US', 'GB', 'SG', 'PH', 'TH')
DROPPED = ('BR', 'MY', 'ID')


class PublicationPolicyTests(SimpleTestCase):
    def policy(self):
        return json.loads((settings.BASE_DIR / 'contracts/publication-policy.json').read_text())

    def test_whitelist_is_the_six_launch_territories(self):
        self.assertEqual(tuple(self.policy()['whitelist']), LAUNCH)
        self.assertEqual(set(settings.MAISON_PUBLICATION_TERRITORIES), set(LAUNCH))

    def test_deferred_regions_are_not_publication_territories(self):
        deferred = set(self.policy()['deferred'])
        self.assertEqual(len(deferred), 41)
        self.assertFalse(deferred & set(settings.MAISON_PUBLICATION_TERRITORIES))

    def test_br_my_id_are_deferred_not_out_of_scope_with_the_owner_decision(self):
        p = self.policy()
        self.assertTrue(set(DROPPED) <= set(p['deferred']))
        self.assertFalse(set(DROPPED) & (set(p['out_of_scope']) | set(p['excluded_pending']) | set(p['whitelist'])))
        amendment = p['owner_amendment_2026_11_29']
        self.assertIn('must not involve extra cost, complexity or outside communication', amendment['decision_as_relayed'])
        self.assertIn('deferred', amendment['effect'])

    def test_deferred_and_whitelist_are_disjoint_from_excluded(self):
        p = self.policy()
        self.assertFalse((set(p['deferred']) | set(p['whitelist'])) & (set(p['out_of_scope']) | set(p['excluded_pending'])))

    def test_dropped_regions_have_no_account_mode_or_notice(self):
        notices = json.loads((settings.BASE_DIR / 'contracts/territory-notices.json').read_text())
        for code in DROPPED:
            self.assertNotIn(code, settings.MAISON_ACCOUNT_MODES)
            self.assertNotIn(code, notices)
        self.assertEqual(set(settings.MAISON_ACCOUNT_MODES), set(LAUNCH))
        self.assertEqual(set(notices), set(LAUNCH))
