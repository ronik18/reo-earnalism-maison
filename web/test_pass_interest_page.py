"""Pass page: the member-only interest card, its exact copy, and the unchanged free price."""
from django.test import TestCase, override_settings

from .test_funnel_pages import SeedFixture

COPY = [
    "Tell us what the Pass should include",
    "Audio is free while we grow. If we start a Pass, which part should it cover?",
    "Later parts of a series",
    "Email me before anything changes",
    "Save my answer",
    "Saved. You can change this any time.",
]


@override_settings(FREE_ACCESS_ENABLED=True)
class PassInterestPageTests(SeedFixture, TestCase):
    def test_member_sees_card_with_exact_copy_and_option_order(self):
        self.login()
        html = self.client.get("/en/pass/").content.decode()
        for text in COPY:
            self.assertIn(text, html)
        order = [html.index(f'value="{v}"') for v in ("audio", "parts", "both", "neither")]
        self.assertEqual(order, sorted(order))
        for label in ("Audio", "Later parts of a series", "Both", "Neither"):
            self.assertIn(label, html)
        self.assertIn('id="pass-interest"', html)

    def test_member_card_is_hidden_without_javascript_and_the_form_never_posts_nowhere(self):
        """Saving needs the script (it PUTs to the API). Without it the card stays hidden rather than offering a
        button that does nothing; the script un-hides it when it binds."""
        self.login()
        html = self.client.get("/en/pass/").content.decode()
        opening = html.split('id="pass-interest-card"', 1)[1].split(">", 1)[0]
        self.assertIn("hidden", opening)
        self.assertNotIn("javascript:", html.split('id="pass-interest"', 1)[1].split(">", 1)[0])

    def test_anonymous_sign_in_card_is_not_hidden(self):
        html = self.client.get("/en/pass/").content.decode()
        opening = html.split('id="pass-interest-card"', 1)[1].split(">", 1)[0]
        self.assertNotIn("hidden", opening)

    def test_anonymous_sees_sign_in_not_the_form(self):
        html = self.client.get("/en/pass/").content.decode()
        self.assertNotIn('id="pass-interest"', html)
        self.assertNotIn('name="choice"', html)
        self.assertIn("/en/sign-in/?return_to=", html)
        self.assertIn("Tell us what the Pass should include", html)

    def test_price_is_still_free_with_struck_reference_prices(self):
        self.login()
        html = self.client.get("/en/pass/").content.decode()
        self.assertIn("<s>₹99</s>", html)
        self.assertIn("<s>₹999</s>", html)

    def test_card_never_promises_a_charge_or_an_end_to_free_access(self):
        self.login()
        html = self.client.get("/en/pass/").content.decode()
        card = html.split('id="pass-interest-card"', 1)[1].split("</section>", 1)[0]
        for word in ("will be charged", "ending", "will end", "no longer free", "pay "):
            self.assertNotIn(word, card.lower())

    def test_privacy_notice_has_the_pass_answer_sentence(self):
        html = self.client.get("/en/privacy/").content.decode()
        self.assertIn("If you answer the Pass question, we keep your answer with your account until you delete it or the account.", html)
