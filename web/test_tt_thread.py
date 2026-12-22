"""The woollen-thread artwork, the tt base stylesheet and the thread tags."""
import importlib.util
import re
from pathlib import Path
from xml.etree import ElementTree

from django.conf import settings
from django.template import Context, Template
from django.test import SimpleTestCase

STATIC = Path(settings.BASE_DIR) / "static/maison"
THREAD = STATIC / "tt/thread"
BUILDER = Path(settings.BASE_DIR) / "design-review/prototypes/thread-and-tongues/build_thread.py"
NAMES = ("rule", "rule-knot", "hero-line", "seam-knot", "strand", "knot")
PALETTE = {
    "#FBF6EC", "#F1E6D2", "#EBD3CF", "#5A1426", "#3A0C18", "#2A0B14", "#5E4148", "#7A5A1E", "#E9D29A", "#B58D3F",
    "#B5852F", "#E2C078", "#FFF0C6", "#6E4A1C",  # thread
    "#FFFDF7", "#1B050A",  # card paper and button shadow, from the boards
}


def build_all():
    # The folder name has hyphens, so the builder is loaded by path.
    spec = importlib.util.spec_from_file_location("build_thread", BUILDER)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.build_all()


def render(source, **context):
    return Template(source).render(Context(context))


class ThreadFilesTests(SimpleTestCase):
    def test_each_thread_file_is_small_safe_svg(self):
        for name in NAMES:
            with self.subTest(name=name):
                text = (THREAD / f"{name}.svg").read_text()
                self.assertLessEqual(len(text.encode()), 12_000)
                for banned in ("style=", "<script", 'href="http', "<foreignObject"):
                    self.assertNotIn(banned, text)
                ElementTree.fromstring(text)

    def test_filters_cover_the_canvas_so_a_straight_strand_is_not_lost(self):
        # A filter sized from the bounding box of a straight line has no height and draws nothing.
        for name in NAMES:
            with self.subTest(name=name):
                text = (THREAD / f"{name}.svg").read_text()
                self.assertEqual(text.count("<filter "), text.count('filterUnits="userSpaceOnUse"'))

    def test_build_is_repeatable(self):
        self.assertEqual(build_all(), {p.name: p.read_text() for p in THREAD.glob("*.svg")})


class ThreadTagTests(SimpleTestCase):
    def test_progress_rounds_to_the_nearest_five_and_carries_its_label(self):
        html = render("{% load thread %}{% thread_progress 12 28 'Minute 12 of 28' %}")
        self.assertIn('class="tt-progress tt-p-45"', html)
        self.assertIn('role="img" aria-label="Minute 12 of 28"', html)
        self.assertNotIn("style=", html)

    def test_progress_clamps_and_survives_a_zero_total(self):
        self.assertIn("tt-p-100", render("{% load thread %}{% thread_progress 40 28 'x' %}"))
        self.assertIn("tt-p-0", render("{% load thread %}{% thread_progress 3 0 'x' %}"))
        self.assertIn("tt-p-0", render("{% load thread %}{% thread_progress -3 28 'x' %}"))
        self.assertIn("tt-p-0", render("{% load thread %}{% thread_progress missing missing 'x' %}"))

    def test_progress_escapes_its_label(self):
        html = render("{% load thread %}{% thread_progress 1 2 label %}", label='a "b" <c>')
        self.assertIn('aria-label="a &quot;b&quot; &lt;c&gt;"', html)

    def test_rule_is_decorative_and_has_no_inline_style(self):
        html = render("{% load thread %}{% thread_rule knot='centre' %}")
        self.assertIn('class="tt-rule tt-rule--centre"', html)
        self.assertIn('aria-hidden="true"', html)
        self.assertNotIn("style=", html)

    def test_rule_uses_the_plain_thread_only_without_a_knot(self):
        plain = render("{% load thread %}{% thread_rule %}")
        self.assertRegex(plain, r'src="/static/maison/tt/thread/rule\.svg\?v=[0-9a-f]{12}"')
        for knot in ("left", "centre", "right"):
            html = render("{% load thread %}{% thread_rule knot=knot %}", knot=knot)
            self.assertIn("/tt/thread/rule-knot.svg?v=", html)

    def test_knot_is_decorative_and_versioned(self):
        html = render("{% load thread %}{% thread_knot %}")
        self.assertRegex(html, r'src="/static/maison/tt/thread/knot\.svg\?v=[0-9a-f]{12}"')
        self.assertIn('alt="" aria-hidden="true"', html)


class TokenTests(SimpleTestCase):
    def setUp(self):
        self.css = (STATIC / "tt/tt.css").read_text()

    def test_stylesheet_fits_its_budget_and_uses_only_the_palette(self):
        self.assertLessEqual(len(self.css.encode()), 24_000)
        self.assertLessEqual(set(re.findall(r"#[0-9A-Fa-f]{6}\b", self.css.upper())), PALETTE)

    def test_every_five_percent_step_exists(self):
        for step in range(0, 101, 5):
            self.assertIn(f".tt-p-{step}{{", self.css)

    def test_every_rule_is_scoped_to_the_new_design(self):
        css = re.sub(r"/\*.*?\*/", "", self.css, flags=re.S)
        for prelude in re.findall(r"([^{}]+)\{", css):
            prelude = prelude.strip()
            if prelude.startswith("@"):
                continue
            for selector in re.split(r",(?![^()]*\))", prelude):
                self.assertRegex(selector.strip(), r"^(\.tt-|body\.tt(?![-\w]))")
