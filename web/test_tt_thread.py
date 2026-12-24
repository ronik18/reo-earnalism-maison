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
NAMES = ("rule", "rule-knot", "hero-line", "hero-line-phone", "seam-knot", "strand", "knot")
PALETTE = {
    "#FBF6EC", "#F1E6D2", "#EBD3CF", "#5A1426", "#3A0C18", "#2A0B14", "#5E4148", "#7A5A1E", "#E9D29A", "#B58D3F",
    "#B5852F", "#E2C078", "#FFF0C6", "#6E4A1C",  # thread
    "#FFFDF7", "#1B050A",  # card paper and button shadow, from the boards
}

# The only selectors in tt.css that may start outside the design. room.css puts smooth scrolling on html, while the
# member's own Reduce motion setting is a class on body, so the rule that stops the scroll has to look up from html.
SCOPE_EXCEPTIONS = {"html:has(body.tt.reduced-motion)"}


# Every colour CSS has a name for (CSS Color 4). transparent and currentcolor are not in it: they add no colour of their own.
NAMED_COLOURS = """
aliceblue antiquewhite aqua aquamarine azure beige bisque black blanchedalmond blue blueviolet brown burlywood cadetblue
chartreuse chocolate coral cornflowerblue cornsilk crimson cyan darkblue darkcyan darkgoldenrod darkgray darkgreen darkgrey
darkkhaki darkmagenta darkolivegreen darkorange darkorchid darkred darksalmon darkseagreen darkslateblue darkslategray
darkslategrey darkturquoise darkviolet deeppink deepskyblue dimgray dimgrey dodgerblue firebrick floralwhite forestgreen
fuchsia gainsboro ghostwhite gold goldenrod gray green greenyellow grey honeydew hotpink indianred indigo ivory khaki lavender
lavenderblush lawngreen lemonchiffon lightblue lightcoral lightcyan lightgoldenrodyellow lightgray lightgreen lightgrey
lightpink lightsalmon lightseagreen lightskyblue lightslategray lightslategrey lightsteelblue lightyellow lime limegreen linen
magenta maroon mediumaquamarine mediumblue mediumorchid mediumpurple mediumseagreen mediumslateblue mediumspringgreen
mediumturquoise mediumvioletred midnightblue mintcream mistyrose moccasin navajowhite navy oldlace olive olivedrab orange
orangered orchid palegoldenrod palegreen paleturquoise palevioletred papayawhip peachpuff peru pink plum powderblue purple
rebeccapurple red rosybrown royalblue saddlebrown salmon sandybrown seagreen seashell sienna silver skyblue slateblue slategray
slategrey snow springgreen steelblue tan teal thistle tomato turquoise violet wheat white whitesmoke yellow yellowgreen
""".split()


def build_all():
    # The folder name has hyphens, so the builder is loaded by path.
    spec = importlib.util.spec_from_file_location("build_thread", BUILDER)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.build_all()


def colour_offences(css):
    """Every colour in the stylesheet that is not written as a palette colour."""
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    offences = [found for found in re.findall(r"#[0-9A-Fa-f]{3,8}\b", css) if found.upper() not in PALETTE]
    triples = {tuple(int(colour[i:i + 2], 16) for i in (1, 3, 5)) for colour in PALETTE}
    for value in re.findall(r"[{;]\s*[-\w]+\s*:([^;{}]*)", css):
        # A name inside a file address or a quoted font or text is not a colour.
        plain = re.sub(r"url\([^)]*\)|\"[^\"]*\"|'[^']*'", "", value)
        offences += re.findall(rf"(?<![-\w])(?:{'|'.join(NAMED_COLOURS)})(?![-\w(])", plain, flags=re.I)
        # A drawing written into the sheet has its own colours, which may be named too.
        offences += re.findall(rf"(?:fill|stroke|stop-color|flood-color)=['\"](?:{'|'.join(NAMED_COLOURS)})['\"]", value, flags=re.I)
        offences += re.findall(r"\bhsla?\([^)]*\)", value, flags=re.I)
        for function, arguments in re.findall(r"\b(rgba?)\(([^)]*)\)", value, flags=re.I):
            channels = re.split(r"[\s,/]+", arguments.strip())[:3]
            if not all(c.isdigit() for c in channels) or tuple(map(int, channels)) not in triples:
                offences.append(f"{function}({arguments})")
    return offences


def declarations(css, selector):
    """The declarations of every top-level rule that lists this selector, the later ones winning."""
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    while "@" in css:
        css = re.sub(r"@[^{}]*\{(?:[^{}]*\{[^{}]*\})*[^{}]*\}", "", css)
    found = {}
    for prelude, body in re.findall(r"([^{}]+)\{([^{}]*)\}", css):
        if selector in [part.strip() for part in prelude.split(",")]:
            found.update((name.strip(), value.strip()) for name, _, value in
                         (line.partition(":") for line in body.split(";")) if value)
    return found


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

    def test_rule_refuses_an_unknown_knot_position(self):
        with self.assertRaises(ValueError):
            render("{% load thread %}{% thread_rule knot='middle' %}")

    def test_knot_is_decorative_and_versioned(self):
        html = render("{% load thread %}{% thread_knot %}")
        self.assertRegex(html, r'src="/static/maison/tt/thread/knot\.svg\?v=[0-9a-f]{12}"')
        self.assertIn('alt="" aria-hidden="true"', html)


class TokenTests(SimpleTestCase):
    def setUp(self):
        self.css = (STATIC / "tt/tt.css").read_text()

    def test_stylesheet_fits_its_budget_and_uses_only_the_palette(self):
        self.assertLessEqual(len(self.css.encode()), 24_000)
        self.assertEqual(colour_offences(self.css), [])

    def test_a_standing_book_s_back_board_is_kept_behind_its_picture(self):
        """Safari's engine painted the board over the picture: each standing book was a blank cloth oblong (23 December 2026)."""
        self.assertEqual(declarations(self.css, ".tt-book3__body::after")["z-index"], "-1")

    def test_the_palette_check_catches_every_way_of_writing_a_colour(self):
        for value in ("#fff", "#FFFA", "#123456", "#5A142680", "white", "1px solid Black", "red", "gold",
                      "gray", "grey", "rebeccapurple", "2px solid Tomato", "linear-gradient(navy,transparent)",
                      "url(\"data:image/svg+xml,%3Csvg fill='teal'%3E\")", "rgb(0,0,0)", "rgba(255, 255, 255, .5)", "rgb(90 20 39)", "hsl(0,0%,0%)"):
            with self.subTest(value=value):
                self.assertTrue(colour_offences(f".tt-x{{color:{value}}}"))
        clean = ".tt-x{color:var(--tt-gold-text);white-space:nowrap;background:rgba(90,20,38,.5) #fbf6ec}"
        self.assertEqual(colour_offences(clean), [])
        self.assertEqual(colour_offences(".tt-x{color:transparent;fill:currentColor;background:url(thread/red.svg);font-family:'Linen'}"), [])

    def test_every_stylesheet_of_the_design_keeps_to_the_palette(self):
        for sheet in sorted((STATIC / "tt").glob("*.css")):
            with self.subTest(sheet=sheet.name):
                self.assertEqual(colour_offences(sheet.read_text()), [])

    def test_focus_ring_is_burgundy_on_light_grounds_and_gold_on_burgundy(self):
        ring = declarations(self.css, "body.tt :focus-visible")
        self.assertEqual((ring["outline"], ring["outline-offset"]), ("3px solid var(--tt-accent)", "3px"))
        for light in ("body.tt", ".tt-card", ".tt-field"):
            self.assertEqual(declarations(self.css, light)["--tt-accent"], "var(--tt-binding)", light)
        self.assertEqual(declarations(self.css, ".tt-linen")["--tt-accent"], "var(--tt-gold-on-binding)")
        # A card or field that is itself focused on linen has its ring on the linen, outside it.
        for outer in ("body.tt .tt-linen .tt-card:focus-visible", "body.tt .tt-linen .tt-field:focus-visible"):
            self.assertEqual(declarations(self.css, outer)["outline-color"], "var(--tt-gold-on-binding)", outer)

    def test_components_take_their_colours_from_the_ground_they_sit_on(self):
        paper, linen = declarations(self.css, ".tt-card"), declarations(self.css, ".tt-linen")
        ground = ("--tt-accent", "--tt-accent-hover", "--tt-on-accent", "--tt-label", "--tt-tag-line")
        for name in ground:
            self.assertNotEqual(paper[name], linen[name], name)
        for selector, name, value in (
                ("body.tt a:not([class])", "color", "var(--tt-accent)"),
                (".tt-eyebrow", "color", "var(--tt-label)"),
                (".tt-tag", "color", "var(--tt-label)"),
                (".tt-chip", "color", "var(--tt-accent)"),
                (".tt-chip.is-on", "color", "var(--tt-on-accent)"),
                (".tt-btn--ghost", "color", "var(--tt-accent)"),
                (".tt-btn--primary", "background", "var(--tt-accent)"),
                (".tt-btn--primary", "color", "var(--tt-on-accent)"),
                (".tt-seg>*", "color", "var(--tt-accent)"),
                (".tt-seg>.is-on", "background", "var(--tt-accent)"),
                (".tt-progress__rest", "border-top", "2px dotted var(--tt-label)")):
            self.assertEqual(declarations(self.css, selector)[name], value, f"{selector} {name}")
        # One mechanism only: no linen override that would also reach a card placed on the linen.
        self.assertNotRegex(self.css, r"\.tt-linen \.tt-(btn|chip|seg|tag|eyebrow|progress)")

    def test_segments_can_wrap_on_a_narrow_phone(self):
        self.assertEqual(declarations(self.css, ".tt-seg")["flex-wrap"], "wrap")
        self.assertNotIn("white-space", declarations(self.css, ".tt-seg>*"))

    def test_chip_and_segment_buttons_show_a_pointer(self):
        for selector in (".tt-chip", ".tt-seg>*"):
            self.assertEqual(declarations(self.css, selector)["cursor"], "pointer", selector)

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
                if selector.strip() not in SCOPE_EXCEPTIONS:
                    self.assertRegex(selector.strip(), r"^(\.tt-|body\.tt(?![-\w]))")

    def test_reduce_motion_also_stops_the_page_scroll(self):
        for selector in SCOPE_EXCEPTIONS:
            self.assertEqual(declarations(self.css, selector), {"scroll-behavior": "auto"}, selector)
