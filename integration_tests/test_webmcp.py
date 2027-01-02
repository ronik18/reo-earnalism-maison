"""The browser tools of /webmcp.js, in a browser: each name of the API is played by a stand-in that only keeps what it is
given, because no engine of this suite has the API itself. The tools are then run for real, against this server.

Run: ``npm run build``, then ``python manage.py test integration_tests.test_webmcp``.
"""
from django.test import override_settings

from integration_tests.production_like import ProductionLikeTestCase
from learning.models import Lesson, Track

STAND_IN = """({place, strict}) => {
    window.kept = [];
    const host = {registerTool(tool) { window.kept.push(tool); return strict ? Promise.reject(new DOMException('no', 'InvalidStateError')) : undefined; }};
    const [owner, name] = place.split('.');
    Object.defineProperty({window, document, navigator}[owner], name, {value: host, configurable: true});
}"""
NAMES = ["search_books", "get_book", "list_learning_series"]
RUN = "([name, input]) => window.kept.find(tool => tool.name === name).execute(input, {})"


@override_settings(MAISON_DESIGN="tt")
class WebMCPTests(ProductionLikeTestCase):
    def page_with(self, place, strict=False, size=(1440, 900)):
        page, faults = self.watched(self.visitor(*size))
        if place:
            page.add_init_script(f"({STAND_IN})({{place: {place!r}, strict: {str(strict).lower()}}})")
        page.goto("/en/")
        page.wait_for_load_state("networkidle")
        return page, faults

    def test_each_name_of_the_api_gets_the_tools_on_page_load(self):
        for place in ("window.toolManager", "document.modelContext", "navigator.modelContext"):
            for size in ((390, 844), (1440, 900)):
                with self.subTest(place=place, size=size):
                    page, faults = self.page_with(place, size=size)
                    tools = page.evaluate("window.kept.map(({execute, ...said}) => ({...said, runs: typeof execute}))")
                    self.assertEqual([tool["name"] for tool in tools], NAMES)
                    for tool in tools:
                        said = tool["naturalLanguageProperties"] if place == "window.toolManager" else tool
                        self.assertEqual(tool["runs"], "function")
                        self.assertTrue(said["description"])
                        self.assertEqual((said["inputSchema"]["type"], said["outputSchema"]["type"]), ("object", "object"))
                        self.assertEqual(said["annotations"], {"effectHint": "none", "outputTrustHint": "trusted", "audienceHint": "user"}
                                         if place == "window.toolManager" else {"readOnlyHint": True})
                    self.assertEqual(faults, [])

    def test_the_tools_answer_and_say_what_is_wrong(self):
        guide = Track.objects.create(title="Reading slowly", locale="en", description="One idea a day.", access="free", published=True)
        Lesson.objects.create(track=guide, title="One", ordinal=1)
        page, faults = self.page_with("document.modelContext")
        found = page.evaluate(RUN, ["search_books", {"language": "bn"}])["books"]
        self.assertTrue(found)
        book = page.evaluate(RUN, ["get_book", {"id": found[0]["id"]}])
        self.assertEqual((book["title"], book["url"]), (found[0]["title"], f"{self.live_server_url}/en/titles/{found[0]['id']}/"))
        self.assertEqual([row["title"] for row in page.evaluate(RUN, ["list_learning_series", {}])["series"]], ["Reading slowly"])
        refused = page.evaluate(f"input => ({RUN})(input).then(() => null, error => error.message)", ["get_book", {"id": "99999999-9999-4999-8999-999999999999"}])
        self.assertIn("No published book", refused)
        self.assertEqual(faults, [])

    def test_a_browser_that_refuses_or_has_no_api_is_left_alone(self):
        for place, strict in ((None, False), ("navigator.modelContext", True)):
            with self.subTest(place=place):
                self.assertEqual(self.page_with(place, strict)[1], [])
