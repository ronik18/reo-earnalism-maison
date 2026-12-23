"""The suites that do not depend on a design, run again under the Thread and Tongues design. Each still runs under the
present design in its own module."""
import re

from django.test import SimpleTestCase, TestCase, override_settings

from library.models import Work

from . import (test_english_interface, test_free_pass, test_funnel_pages, test_legal, test_magic_signin, test_no_child_data,
               test_parallel_reader, test_pass_markets, test_site_quality, test_territory_notices, test_unified_language)
from .templatetags.maison import mark_bengali
from .tt_testing import BENGALI, ENGLISH, TTPageCase

RERUN = (test_site_quality, test_english_interface, test_unified_language, test_no_child_data, test_parallel_reader, test_free_pass,
         test_pass_markets, test_territory_notices, test_magic_signin, test_funnel_pages, test_legal)

# Tests that pin markup only the present design has, as "module.Class.test", with the reason. NewMarkupTests and NewPlayLinkTests
# below hold the new design to the same promises in its own markup.
BF_ONLY = {
    "test_funnel_pages.PlayAttributionTests.test_the_funnel_link_is_the_play_story_link_itself":
        'pins class="button secondary" on the Play story link; the new book page draws it as a .tt-btn',
    "test_funnel_pages.PrivacyNoticeTests.test_privacy_page_has_visit_counting_section":
        "pins a bare <h2>Visit counting</h2>; the new headings carry a class and the id their \"On this page\" link goes to",
    "test_site_quality.SiteQualityTests.test_bengali_fragments_carry_their_edition_language":
        'pins the bare <h1> and author <p> of the book page and span class="a" on the cards; the new ones carry tt- classes',
}


def cases(module):
    """The test classes a module defines itself, not those it imports."""
    return [value for value in vars(module).values()
            if isinstance(value, type) and issubclass(value, SimpleTestCase) and value.__module__ == module.__name__]


def short_name(module, case):
    return f"{module.__name__.rpartition('.')[2]}.{case.__name__}"


def under_tt(module, case):
    # A test set to None is not collected.
    left_out = {name: None for name in dir(case) if f"{short_name(module, case)}.{name}" in BF_ONLY}
    return override_settings(MAISON_DESIGN="tt")(type(f"TT{case.__name__}", (case,), {"__module__": __name__, **left_out}))


for _module in RERUN:
    for _case in cases(_module):
        _new = under_tt(_module, _case)
        if _new.__name__ in globals():
            raise RuntimeError(f"Two rerun classes are named {_new.__name__}")
        globals()[_new.__name__] = _new
del _module, _case, _new  # a class left under a second name would run twice


class RerunTests(SimpleTestCase):
    def test_every_suite_is_run_again_under_the_new_design(self):
        for module in RERUN:
            self.assertTrue(cases(module), module.__name__)
            for case in cases(module):
                again = globals()[f"TT{case.__name__}"]
                self.assertTrue(issubclass(again, case))
                self.assertEqual(again._overridden_settings["MAISON_DESIGN"], "tt")

    def test_each_test_left_out_exists_and_says_why(self):
        known = {f"{short_name(module, case)}.{name}" for module in RERUN for case in cases(module) for name in dir(case)
                 if name.startswith("test")}
        self.assertLessEqual(set(BF_ONLY), known)
        for name, reason in BF_ONLY.items():
            self.assertGreater(len(reason), 20, name)


@override_settings(MAISON_DESIGN="tt")
class NewPlayLinkTests(test_funnel_pages.PlayFixture, TestCase):
    def test_the_funnel_link_is_the_play_story_link_itself(self):
        html = self.client.get(f"/en/titles/{self.edition.pk}/").content.decode()
        self.assertIn("tt-bk", html)
        counted = re.findall(r'<a [^>]*data-funnel-event="format_switched"[^>]*>', html)
        self.assertEqual(len(counted), 1)
        self.assertIn(f' href="/en/play/{self.edition.pk}/"', counted[0])


@override_settings(MAISON_DESIGN="tt")
class NewMarkupTests(TTPageCase):
    def html(self, url):
        return self.client.get(url).content.decode()

    def test_privacy_page_has_visit_counting_section(self):
        html = self.html("/en/privacy/")
        self.assertRegex(html, r'<h2 class="tt-h3" id="s-visit-counting">Visit counting</h2>')
        for phrase in ("Earnalism counts how often title pages, free previews, sign-ins, finished previews or chapters and switches to Listen or Watch happen",
                       "Only these totals are kept, in Earnalism&#x27;s own database", "no outside analytics service is used",
                       "Global Privacy Control or Do Not Track, nothing is counted", "You can also turn counting off for this browser on this page"):
            self.assertIn(phrase, html)

    def test_bengali_fragments_carry_their_edition_language(self):
        reader = f"/en/read/{BENGALI}/40000000-0000-4000-8000-000000000002/"
        self.assertRegex(self.html(f"/en/titles/{BENGALI}/"), r'<h1 class="tt-h1" lang="bn">[^<]+</h1><p class="tt-bk__by" lang="en">Maison local fixture authors</p>')
        self.assertRegex(self.html(reader), r'<span class="room-evening-title" lang="bn">')
        Work.objects.filter(editions__id=ENGLISH).update(creators=["রবীন্দ্রনাথ ঠাকুর"])
        self.assertRegex(self.html(f"/en/titles/{ENGLISH}/"), r'<h1 class="tt-h1" lang="en">[^<]+</h1><p class="tt-bk__by" lang="bn">রবীন্দ্রনাথ ঠাকুর</p>')
        explore = self.html("/en/explore/")
        self.assertEqual(explore.count('<span class="tt-cover__a" lang="bn">রবীন্দ্রনাথ ঠাকুর</span>'), 2)
        self.assertNotIn('lang="en">রবীন্দ্রনাথ', explore)
        self.assertRegex(self.html("/en/"), r'<[a-z]+[^>]* lang="bn"[^>]*>রবীন্দ্রনাথ ঠাকুর<')
        for path in ("/en/", "/en/explore/", "/en/learn/", f"/en/titles/{BENGALI}/", reader):
            parser = test_site_quality.UnmarkedBengali()
            parser.feed(self.html(path).split("</head>", 1)[1])
            self.assertEqual(parser.found, [], path)


class MixedTextTests(SimpleTestCase):
    def test_each_bengali_run_of_a_mixed_text_is_marked_and_the_rest_is_escaped(self):
        self.assertEqual(mark_bengali("OK <b>: Maison audio for গল্পগুচ্ছ বই (reader)"), 'OK &lt;b&gt;: Maison audio for <span lang="bn">গল্পগুচ্ছ বই</span> (reader)')
        self.assertEqual(mark_bengali("ready"), "ready")
        self.assertEqual(mark_bengali(None), "")
