"""The Earnalism Pass page of the Thread and Tongues design: in every state the same lines, prices, actions and forms as the present page."""
import json
import re
from collections import Counter
from datetime import timedelta
from html.parser import HTMLParser
from pathlib import Path
from unittest import mock

from django.conf import settings
from django.contrib.auth import get_user_model
from django.test import SimpleTestCase, override_settings
from django.utils import timezone

from billing import founding, market_pass
from billing.models import Offer, Order
from billing.subscription_models import BillingPlan, Subscription
from billing.testing import declare_residence
from core.models import PassInterest

from .i18n import STRINGS
from .middleware import IN_APP_TOKEN
from .test_pass_markets import GB_PRICE, LOCK, MARKETS, US_PRICE
from .test_tt_library import main, words
from .test_tt_shell import motion_offences
from .test_tt_thread import colour_offences
from .tt_testing import TTPageCase

URL = "/en/pass/"
READER = "/en/read/20000000-0000-4000-8000-000000000001/?anchor=sample&offset=3"
TEMPLATE = "web/tt/pass.html"
CSS = Path(settings.BASE_DIR) / "static/maison/tt/pages.css"
BLOCKS = {"a", "article", "aside", "button", "div", "fieldset", "form", "h1", "h2", "h3", "label", "legend", "p", "s", "section"}


class _Said(HTMLParser):
    """What the page tells and offers a reader, in countable pieces.
    text: each line of text and each accessible name, how often it is said; not where.
    controls: each link, form, field, button and element with an id, by its tag and its KEPT attributes. A link, button or label
    also carries the words inside it, and a label the value of the field inside it, so words cannot move to another action.
    articles: the whole text of each article in order, so a price stays with its heading and its note."""
    KEPT = ("href", "rel", "target", "action", "method", "id", "type", "name", "value", "checked", "required", "disabled", "hidden",
            "novalidate", "role", "aria-live", "aria-labelledby")
    WORDED = ("a", "button", "label", "article")

    def __init__(self, html):
        super().__init__()
        self.text, self.controls, self.articles, self._line, self._open = Counter(), Counter(), Counter(), "", []
        self.feed(html)
        self.close()
        self.flush()

    def flush(self):
        line = " ".join(self._line.split())
        if line:
            self.text[line] += 1
        self._line = ""

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag in BLOCKS:
            self.flush()
        if attrs.get("aria-label"):
            self.text["named: " + attrs["aria-label"]] += 1
        kept = tuple((name, attrs[name]) for name in self.KEPT if name in attrs)
        if tag in self.WORDED:
            self._open.append((tag, kept, []))
        elif tag in ("form", "input", "select", "textarea", "fieldset") or tag != "main" and "id" in attrs:
            self.controls[(tag, kept)] += 1
        if tag == "input":
            for _, _, inside in self._open:
                inside.append(f"[{attrs.get('name')}={attrs.get('value')}]")

    def handle_endtag(self, tag):
        if tag in BLOCKS:
            self.flush()
        if tag in self.WORDED:
            _, kept, inside = self._open.pop()
            said = " ".join(" ".join(inside).split())
            if tag == "article":
                self.articles[said] += 1
            else:
                self.controls[(tag, kept, said)] += 1

    def handle_data(self, data):
        self._line += data
        for _, _, inside in self._open:
            inside.append(data)


def actions(html):
    """Each link, in order, with its words."""
    return [(href, words(inside)) for href, inside in re.findall(r'<a [^>]*href="([^"]+)"[^>]*>(.*?)</a>', html, re.S)]


def emphasis(html, holder):
    """The words of each action in the first `holder` element, in order, with how strongly it is drawn, in either design."""
    row = re.search(rf'<div class="{holder}">(.*?)</div>', html, re.S)[1]
    drawn = {"button": "primary", "button secondary": "outlined", "text-link": "text",
             "tt-btn tt-btn--gold": "primary", "tt-btn tt-btn--ghost": "outlined", "tt-ps-link": "text"}
    return [(words(inside), drawn[look]) for look, inside in re.findall(r'<a class="([^"]+)"[^>]*>(.*?)</a>', row, re.S)]


def bootstrap(html):
    found = re.search(r'<script id="commerce-bootstrap" type="application/json">(.*?)</script>', html, re.S)
    return json.loads(found[1]) if found else None


@override_settings(**MARKETS)
class PassCase(TTPageCase):
    """Sets up the states as web/test_pass_page.py, test_pass_markets.py and test_free_pass.py do."""
    territory = "IN"

    def setUp(self):
        super().setUp()
        self.staff = get_user_model().objects.create_superuser("tt-pass-staff@example.test", "Local-Pass-Markets-Strong47")
        self.serial = 0

    def member(self, country=None, **extra):
        self.serial += 1
        user = get_user_model().objects.create_user(f"tt-pass-{self.serial}@example.test", "Local-Pass-Markets-Strong47", is_verified=True, **extra)
        if country:
            declare_residence(user, country)
        return user

    def open_market(self, market, test_only=False):
        plans = market_pass.ensure_market_plans(self.staff, market)
        BillingPlan.objects.filter(pk__in=[plan.pk for plan in plans.values()]).update(merchant_approved_at=timezone.now())
        market_pass.activate_market_plans(self.staff, market)
        Offer.objects.filter(code__startswith=f"pass-{market.lower()}-").update(test_only=test_only)

    def open_india(self):
        founding.ensure_founding_plans(self.staff)
        Offer.objects.filter(code__startswith="founding-pass-").update(approved=True, active=True, test_only=False)
        BillingPlan.objects.filter(offer__code__startswith="founding-pass-").update(merchant_approved_at=timezone.now())

    def subscribe(self, user, status):
        now = timezone.now()
        plan = BillingPlan.objects.get(offer__code="pass-us-month")
        ended = {"cancelled": "canceled", "expired": "expired"}
        serial = f"{self.serial:017d}"
        return Subscription.objects.create(user=user, plan=plan, provider="paddle", market="US", status=status, provider_status=ended.get(status, status),
                                           provider_subscription_id=f"sub_01fixture{serial}", provider_customer_id=f"ctm_01fixture{serial}",
                                           current_period_start=now, current_period_end=now + timedelta(days=30))

    def both(self, url, user=None):
        # The country comes from the edge; no test address sets it.
        with mock.patch("web.views.trusted_territory", return_value=self.territory):
            return super().both(url, user)

    def same(self, user=None, territory="IN", url=URL):
        """The main element of the tt page in this state, once its lines, accessible names, controls with their words, articles and
        commerce bootstrap are shown to be those of the bf page. The order on the page is free."""
        self.territory = territory
        self.assert_parity(url, user=user, template=TEMPLATE)
        bf, tt = self.both(url, user)
        self.assertIn('class="ps"', bf)
        said, says = _Said(main(bf)), _Said(main(tt))
        self.assertEqual(says.text, said.text)
        self.assertEqual(says.controls, said.controls)
        self.assertEqual(says.articles, said.articles)
        self.assertEqual(bootstrap(tt), bootstrap(bf))
        self.assert_policy_clean(tt)
        self.assertEqual(tt.count("<h1"), 1)
        for word in ("countdown", "hurry", "limited time", "only a few", "spots left", "ends in"):
            self.assertNotIn(word, main(tt).lower())
        return main(tt)


class ThreeReadersTests(PassCase):
    def test_guest_member_and_store_app_reader_each_get_their_own_actions(self):
        with override_settings(FREE_ACCESS_ENABLED=True):
            self.assertEqual(actions(self.same()), [
                ("/en/sign-in/?return_to=/en/explore/", "Sign in"), ("/en/sign-up/?return_to=/en/explore/", "Create a free account"),
                ("/en/explore/", "Browse the library"), ("/en/sign-in/?return_to=/en/pass/", "Sign in to answer")])
            self.assertEqual(actions(self.same(self.member())), [
                ("/en/explore/", "Continue for free"), ("/en/explore/", "Browse the library"),
                ("/en/settings/", "Billing history and existing agreements")])
        self.open_india()
        self.open_market("US")
        for free in (True, False):
            for user in (None, self.member("IN")):
                with self.subTest(free=free, user=user and user.email), override_settings(FREE_ACCESS_ENABLED=free):
                    self.app_reader(user)

    def app_reader(self, user):
        with mock.patch.object(self, "client_class", lambda: type(self).client_class(HTTP_USER_AGENT="Mozilla/5.0 " + IN_APP_TOKEN + "1.0")):
            bf, tt = self.both(URL, user)
        self.assertIn("Membership is managed on the web", tt)
        self.assertEqual(_Said(main(tt)).text, _Said(main(bf)).text)
        self.assertEqual(_Said(main(tt)).controls, _Said(main(bf)).controls)
        self.assertEqual(actions(main(tt)), [("/en/explore/", "Explore")])
        self.assertNotRegex(main(tt), r"₹|INR|USD|GBP|Paddle|Razorpay|Founding")
        self.assertIsNone(bootstrap(tt))
        self.assertNotIn('href="/en/pass/', tt)


@override_settings(FREE_ACCESS_ENABLED=True)
class FreePassTests(PassCase):
    def test_a_guest_sees_the_free_page_with_its_reference_values(self):
        html = self.same()
        for line in ("<s>₹99</s>", "<s>₹999</s>"):
            self.assertIn(line, html)
        for key in ("free_pass_title", "free_price", "free_no_payment", "free_reference_explanation", "free_future_choice"):
            self.assertIn(STRINGS[key][0], html)
        self.assertEqual(words(html).count("Planned reference · not charged"), 2)
        self.assertNotIn("commerce-island", html)

    def test_the_reader_is_steered_to_the_same_action_as_on_the_present_page(self):
        for user, first in ((None, "Sign in"), (self.member(), "Continue for free")):
            bf, tt = self.both(URL, user)
            steps = emphasis(main(tt), "tt-ps-acts")
            self.assertEqual(steps, emphasis(main(bf), "actions"))
            self.assertEqual(steps[0], (first, "primary"))
            self.assertEqual([drawn for _, drawn in steps].count("primary"), 1)

    def test_the_place_to_return_to_is_kept_and_never_a_foreign_one(self):
        from urllib.parse import quote
        for user in (None, self.member()):
            self.assertIn(quote(READER, safe="/") if user is None else READER.replace("&", "&amp;"),
                          self.same(user, url=f"{URL}?return_to={quote(READER)}"))
            self.assertNotIn("href=\"https://foreign.invalid", self.same(user, url=f"{URL}?return_to=https://foreign.invalid/"))

    def test_a_member_sees_the_question_with_the_saved_answer_and_the_billing_link(self):
        user = self.member()
        self.assertNotIn("checked", self.same(user))
        self.assertRegex(self.same(user), r'<section[^>]* id="pass-interest-card"[^>]* hidden>')
        for choice in ("audio", "parts", "both", "neither"):
            PassInterest.objects.update_or_create(user=user, defaults={"choice": choice, "notify": choice == "both"})
            html = self.same(user)
            self.assertRegex(html, rf'value="{choice}" checked')
            self.assertEqual(html.count("checked"), 2 if choice == "both" else 1)
        self.assertIn(STRINGS["free_historical_billing"][0], html)

    def test_a_region_without_access_gets_no_offer_and_no_price(self):
        for territory in ("AE", "CN", "ZZ"):
            for user in (None, self.member()):
                html = self.same(user, territory)
                self.assertIn("Access is not available in this region.", html)
                self.assertNotIn("₹", html)
                self.assertNotIn("/en/sign-up/", html)

    def test_open_offers_stay_off_the_free_page(self):
        self.open_india()
        self.open_market("US")
        for country in ("IN", "US"):
            for user in (None, self.member(country)):
                self.assertNotRegex(self.same(user, country), r"USD|INR \d|Paddle|residence-form")

    def test_the_listed_staff_account_sees_the_test_offer_and_its_notice(self):
        listed, asked, other = self.member("US", is_staff=True), self.member(is_staff=True), self.member("US")
        self.open_market("US", test_only=True)
        with override_settings(MAISON_SANDBOX_QUALIFIERS=frozenset({listed.email, asked.email})):
            html = self.same(listed, "US")
            self.assertIn("visible to your staff account alone", html)
            self.assertIn("Founding member: " + US_PRICE, html)
            self.assertIn("Where do you live?", self.same(asked, "US"))
            self.assertNotIn("USD", self.same(other, "US"))


class PaidPassTests(PassCase):
    def test_the_founding_offer_reads_its_prices_from_the_offers(self):
        self.open_india()
        for user in (None, self.member("IN")):
            html = self.same(user)
            self.assertIn("Founding member: INR 99/month or INR 999/year — " + LOCK[0].lower() + LOCK[1:], html)
            self.assertIn("Paid once; it does not renew.", html)
            self.assertIn("Reading stays free. The Pass adds Play story (audio).", html)
        Offer.objects.filter(code="founding-pass-month").update(price_minor=12950)
        Offer.objects.filter(code="founding-pass-year").update(price_minor=129900)
        self.assertIn("INR 129.50/month or INR 1299/year", self.same())

    def test_a_returning_member_keeps_the_price_they_joined_at(self):
        self.open_india()
        user, first = self.member("IN"), Offer.objects.get(code="founding-pass-month")
        Order.objects.create(user=user, offer=first, operation_id="00000000-0000-4000-8000-000000000911", request_sha256="0" * 64, status="paid",
                             paid_at=timezone.now(), currency="INR", total_minor=first.price_minor, market="IN", provider="razorpay",
                             offer_snapshot={"offer_version": first.version}, expires_at=timezone.now())
        for unit, price in (("month", 12900), ("year", 129900)):
            old = Offer.objects.get(code=f"founding-pass-{unit}")
            new = Offer.objects.create(code=old.code, version=old.version + 1, name=old.name, kind=old.kind, market="IN", provider="razorpay", formats=old.formats,
                                       price_minor=price, currency="INR", duration_seconds=old.duration_seconds, terms_version=old.terms_version,
                                       approved=True, active=True, test_only=False)
            plan = BillingPlan.objects.create(offer=new, interval_unit=unit)
            BillingPlan.objects.filter(pk=plan.pk).update(merchant_approved_at=timezone.now())
        self.assertIn("INR 99/month or INR 999/year", self.same(user))
        self.assertIn("INR 129/month or INR 1299/year", self.same(self.member("IN")))

    def test_each_market_shows_its_own_offer(self):
        for market, price, foreign in (("US", US_PRICE, "GBP|INR|VAT"), ("GB", GB_PRICE, "USD|INR|sales tax")):
            self.open_market(market)
            for user in (None, self.member(market)):
                html = self.same(user, market)
                self.assertIn(f"Founding member: {price} {LOCK}", html)
                self.assertIn("Sold by Paddle.com, our reseller and merchant of record.", html)
                self.assertNotRegex(html, foreign)
        Offer.objects.filter(code="pass-us-month").update(price_minor=449)
        self.assertIn("USD 4.49/month or USD 39/year", self.same(self.member("US"), "US"))

    def test_a_running_pass_is_named_and_an_ended_one_is_not(self):
        self.open_market("US")
        for status in ("active", "past_due", "paused", "cancelled", "expired"):
            with self.subTest(status=status):
                user = self.member("US")
                self.subscribe(user, status)
                html = self.same(user, "US")
                running = status in ("active", "past_due", "paused")
                self.assertEqual(STRINGS["subscription_exists"][0] in words(html), running)

    def test_a_closed_pass_says_so(self):
        for user, territory in ((None, "IN"), (self.member("IN"), "IN"), (self.member("US"), "US"), (None, "US")):
            html = self.same(user, territory)
            self.assertIn("The Pass is not on sale in your country right now.", html)
            self.assertNotRegex(html, r"Founding|INR|USD")

    def test_a_closed_market_with_an_offer_that_can_be_bought_leaves_the_list_to_the_island(self):
        self.open_market("US", test_only=True)
        html = self.same(self.member("US"), "US")
        self.assertNotRegex(html, "not on sale|USD")
        self.assertIn("commerce-island", html)

    def test_an_undeclared_member_is_asked_where_they_live(self):
        for territory in ("IN", "US", "GB"):
            html = self.same(self.member(), territory)
            self.assertIn("Where do you live?", html)
            self.assertEqual(len(re.findall(r'<input[^>]*type="radio"', html)), 3)
            self.assertNotRegex(html, "checked|USD|commerce-island")

    def test_another_country_or_one_without_a_plan_shows_the_rule_and_no_price(self):
        self.open_market("US")
        self.assertIn("Purchases are available from your country of residence.", self.same(self.member("US"), "GB"))
        for country in ("SG", "PH", "TH"):
            for user in (None, self.member(), self.member(country)):
                html = self.same(user, country)
                self.assertIn("There is no paid plan in your country yet.", html)
                self.assertNotRegex(html, "USD|INR|commerce-island")


class PassStyleTests(SimpleTestCase):
    def test_size_motion_colours_and_scope_keep_the_rules_of_the_design(self):
        css = CSS.read_text()
        self.assertLessEqual(CSS.stat().st_size, 24 * 1024)
        self.assertEqual(motion_offences(css), [])
        self.assertEqual(colour_offences(css), [])
        for prelude in re.findall(r"([^{}@]+)\{(?=[^{}]*\})", re.sub(r"/\*.*?\*/", "", css, flags=re.S)):
            for selector in re.split(r",(?![^(]*\))", prelude):
                self.assertRegex(selector.strip(), r"^(\.tt-|body\.tt(?![-\w]))")
