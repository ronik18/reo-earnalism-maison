"""The two scripts of the Thread and Tongues design, in a browser: the home page's shelf and feature pages
(static/maison/tt/home.js, with the rules of home.css that hide what is off stage) and the header's menu
(static/maison/tt/tt.js).

Run: ``python manage.py test integration_tests.test_tt_scripts`` after ``npm run build``.
"""
from urllib.parse import urlsplit

from django.test import override_settings

from integration_tests.browser import BrowserTestCase
from web.tt_testing import add_titles

WIDE, PHONE = {'width': 1280, 'height': 900}, {'width': 390, 'height': 844}
SHELF = """() => [...document.querySelectorAll('#tt-shelf .tt-row>li')].map(item => ({
    title: item.firstElementChild.dataset.title, path: item.firstElementChild.getAttribute('href'),
    off: item.getAttribute('data-off'), visibility: getComputedStyle(item).visibility}))"""
# Whether each cover, then each feature card's link, takes the focus when it is given.
TAKES_FOCUS = """selector => [...document.querySelectorAll(selector)].map(node => {
    document.activeElement.blur(); node.focus({preventScroll: true}); return document.activeElement === node; })"""
COVERS, FEATURE_LINKS = '#tt-shelf .tt-row>li>a', '#tt-features .tt-feature h3>a'


@override_settings(MAISON_DESIGN='tt')
class HomeCarouselBrowserTests(BrowserTestCase):
    def setUp(self):
        super().setUp()
        add_titles(6)  # with the two pilot editions, the eight covers the shelf holds

    def home(self, size=WIDE):
        _, page = self.open(**size)
        page.goto('/en/')
        page.wait_for_function("wide => document.querySelector('#tt-shelf .tt-row').classList.contains('is-flow') === wide",
                               arg=size['width'] >= 900)
        self.assertEqual(len(page.evaluate(SHELF)), 8)
        return page

    def step(self, page, by):
        page.click(f'#tt-shelf [data-tt-step="{by}"]')

    def assert_centre(self, page, index):
        """The cover at `index` is in front, its neighbours on either side of it are the ones next to it round the ring,
        and the panel under the shelf speaks of it."""
        covers = page.evaluate(SHELF)
        self.assertEqual([covers[(index + by) % 8]['off'] for by in (-1, 0, 1)], ['-1', '0', '1'], index)
        self.assertEqual(page.text_content('#tt-shelf [data-say="title"]'), covers[index]['title'])

    def test_the_shelf_goes_round_in_both_directions(self):
        page = self.home()
        self.assert_centre(page, 3)
        for index in (4, 5, 6, 7, 0, 1):  # past the last cover to the first
            self.step(page, 1)
            self.assert_centre(page, index)
        for index in (0, 7, 6):  # and back past the first to the last
            self.step(page, -1)
            self.assert_centre(page, index)

    def test_the_cover_off_the_stage_can_be_neither_seen_nor_reached(self):
        page = self.home()
        for turn in range(8):
            covers = page.evaluate(SHELF)
            away = [index for index, cover in enumerate(covers) if cover['off'] == 'out']
            self.assertEqual(away, [(3 + turn + 4) % 8], 'one cover of eight is behind the stage, opposite the front one')
            on_stage = [index != away[0] for index in range(8)]
            self.assertEqual([cover['visibility'] == 'visible' for cover in covers], on_stage, turn)
            self.assertEqual(page.evaluate(TAKES_FOCUS, COVERS), on_stage, turn)
            self.step(page, 1)
        # By the keyboard: Tab from the link above the row passes over every cover but that one.
        page.focus('#tt-shelf .tt-sechead>a')
        reached = []
        for _ in range(8):
            page.keyboard.press('Tab')
            path = page.evaluate("() => document.activeElement.closest('.tt-row>li') && document.activeElement.getAttribute('href')")
            if not path:
                break
            reached.append(path)
        self.assertEqual(reached, [cover['path'] for cover in page.evaluate(SHELF) if cover['off'] != 'out'])
        self.assertEqual(len(reached), 7)

    def test_a_side_cover_comes_to_the_front_instead_of_opening(self):
        page = self.home()
        page.click('#tt-shelf .tt-row>li[data-off="1"]>a')
        self.assert_centre(page, 4)
        self.assertEqual(urlsplit(page.url).path, '/en/')

    def test_only_the_feature_cards_of_the_page_in_view_can_be_reached(self):
        page = self.home()
        first, second = [True] * 4 + [False] * 4, [False] * 4 + [True] * 4

        def assert_page(number, reachable):
            linked = page.evaluate("() => [...document.querySelectorAll('#tt-features .tt-feature')].map(card => !!card.querySelector('h3>a'))")
            self.assertEqual(page.evaluate("() => [...document.querySelectorAll('#tt-features .tt-feature')].map(card => card.inert)"),
                             [not on for on in reachable])
            self.assertEqual(page.evaluate(TAKES_FOCUS, FEATURE_LINKS), [on for on, link in zip(reachable, linked) if link])
            self.assertEqual(page.get_attribute('#tt-features .tt-index>[aria-pressed="true"] >> nth=0', 'data-tt-page'), str(number))

        assert_page(0, first)
        page.click('#tt-features [data-tt-turn="1"]')
        assert_page(1, second)
        page.click('#tt-features [data-tt-turn="0"]')
        assert_page(0, first)
        page.click('#tt-features [data-tt-page="1"] >> nth=0')
        assert_page(1, second)

    def test_narrowing_lays_everything_out_flat_and_widening_sets_the_stage_again(self):
        page = self.home()
        featured = page.get_attribute('#tt-shelf [data-tt-open]', 'data-first')  # the first cover of the shelf
        self.assertIn(featured, page.evaluate(SHELF)[0]['path'])
        self.assertNotIn(featured, page.get_attribute('#tt-shelf [data-tt-open]', 'href'))  # the button follows the front cover
        label = page.text_content('#tt-features [aria-live]')
        self.step(page, 1)
        self.step(page, 1)
        page.click('#tt-features [data-tt-turn="1"]')

        page.set_viewport_size(PHONE)
        page.wait_for_function("() => !document.querySelector('#tt-shelf .tt-row').classList.contains('is-flow')")
        covers = page.evaluate(SHELF)
        self.assertEqual([(cover['off'], cover['visibility']) for cover in covers], [(None, 'visible')] * 8)
        self.assertEqual(page.evaluate(TAKES_FOCUS, COVERS), [True] * 8)
        self.assertEqual(page.get_attribute('#tt-shelf .tt-row', 'tabindex'), '0')  # the sideways row is scrolled by keyboard
        self.assertEqual(page.evaluate("() => [...document.querySelectorAll('#tt-features .tt-feature')].map(card => card.inert)"), [False] * 8)
        self.assertIsNone(page.get_attribute('#tt-features .tt-line', 'data-page'))
        controls = '#tt-features [data-tt-turn], #tt-features [data-tt-controls], #tt-shelf [data-tt-step], #tt-shelf [data-tt-say]'
        self.assertEqual(page.evaluate("s => [...document.querySelectorAll(s)].filter(node => !node.hidden).length", controls), 0)
        # The panel is no longer turning with the shelf: its button is the featured story's again.
        self.assertIn(featured, page.get_attribute('#tt-shelf [data-tt-open]', 'href'))

        page.set_viewport_size(WIDE)
        page.wait_for_function("() => document.querySelector('#tt-shelf .tt-row').classList.contains('is-flow')")
        self.assert_centre(page, 3)
        self.assertEqual([cover['off'] for cover in page.evaluate(SHELF)].count('out'), 1)
        self.assertIsNone(page.get_attribute('#tt-shelf .tt-row', 'tabindex'))
        self.assertEqual(page.evaluate("() => [...document.querySelectorAll('#tt-features .tt-feature')].map(card => card.inert)"),
                         [False] * 4 + [True] * 4)
        self.assertEqual(page.text_content('#tt-features [aria-live]'), label)

    def test_on_a_phone_a_cover_opens_its_book(self):
        page = self.home(PHONE)
        path = page.evaluate(SHELF)[1]['path']
        page.click('#tt-shelf .tt-row>li:nth-child(2)>a')
        page.wait_for_url(f'**{path}')


@override_settings(MAISON_DESIGN='tt')
class HeaderMenuBrowserTests(BrowserTestCase):
    def menu(self):
        _, page = self.open(390, 1200)  # tall enough to leave page below the open menu
        page.goto('/en/')
        self.assert_menu(page, False)
        return page

    def assert_menu(self, page, opened):
        self.assertEqual(page.get_attribute('.tt-menu-btn', 'aria-expanded'), 'true' if opened else 'false')
        self.assertEqual(page.is_visible('#tt-nav'), opened)

    def focused(self, page):
        return page.evaluate("() => document.activeElement.matches('.tt-menu-btn') ? 'button' : "
                             "document.activeElement === document.querySelector('#tt-nav a') ? 'first link' : document.activeElement.tagName")

    def test_the_button_opens_and_closes_it(self):
        page = self.menu()
        page.click('.tt-menu-btn')
        self.assert_menu(page, True)
        page.click('.tt-menu-btn')
        self.assert_menu(page, False)

    def test_escape_closes_it_and_gives_the_focus_back(self):
        page = self.menu()
        page.focus('.tt-menu-btn')
        page.keyboard.press('Enter')
        self.assert_menu(page, True)
        self.assertEqual(self.focused(page), 'first link')
        page.keyboard.press('Escape')
        self.assert_menu(page, False)
        self.assertEqual(self.focused(page), 'button')

    def test_a_click_outside_closes_it_and_a_click_on_itself_does_not(self):
        page = self.menu()
        page.click('.tt-menu-btn')
        box = page.locator('#tt-nav').bounding_box()
        page.mouse.click(box['x'] + 4, box['y'] + box['height'] / 2)  # the menu's own margin
        self.assert_menu(page, True)
        point = [195, box['y'] + box['height'] + 40]
        self.assertTrue(page.evaluate("""([x, y]) => { const node = document.elementFromPoint(x, y);
            return !!node.closest('main') && !node.closest('a,button,input,label'); }""", point), 'the point is plain page')
        page.mouse.click(*point)
        self.assert_menu(page, False)

    def test_following_a_link_or_widening_the_window_closes_it(self):
        page = self.menu()
        page.evaluate("() => document.getElementById('tt-nav').addEventListener('click', event => event.preventDefault())")
        page.click('.tt-menu-btn')
        page.click('#tt-nav a >> nth=0')
        self.assertEqual(page.get_attribute('.tt-menu-btn', 'aria-expanded'), 'false')
        page.click('.tt-menu-btn')
        self.assert_menu(page, True)
        page.set_viewport_size(WIDE)
        page.wait_for_function("() => document.querySelector('.tt-menu-btn').getAttribute('aria-expanded') === 'false'")
        self.assertFalse(page.evaluate("() => document.getElementById('tt-nav').classList.contains('open')"))
