"""Book profiles for multi-unit Wikisource intake (spec 4.2, 4.3; C1).

A profile's rules run only on a book built with that profile (`pages_to_units`). The no-profile path
(`pages_to_paragraphs`) never reads this module, so every earlier packet converts exactly as before.

Profile fields:
- heading: finds each unit heading in a page's text (noinclude removed); group `t` is the printed title. The match
  spans the whole heading line, so the text before it belongs to the previous unit and the text after it to this one.
- header: a book header dropped before headings are found (its `keep` group, when present, stays), or None.
- rewrite: turns the profile's constructs in one unit's text into the forms the existing page rules convert. It is
  applied to an eligible unit's text only, never to a held unit's.
- figures: whether the book carries figures (English volumes, Task 3).
"""
import re
from typing import Callable, NamedTuple, Optional


class Profile(NamedTuple):
    heading: re.Pattern
    header: Optional[re.Pattern]
    rewrite: Callable[[str], str]
    figures: bool


# কথামালা (1877, 25th edition), bn.wikisource. Headings are bold and x-larger inside {{C|…}}, {{c|…}} or
# {{center|…}}; scan 38-40 set three of them in {{larger|'''…'''}} and scan 78 one in {{larger|…}} without bold.
# Each may follow a <section begin=…/> tag on its line.
_KM_TITLE = r"[^'{}|<>\n\[\]]+?"
KM_HEADING = re.compile(
    r'(?m)^[ \t]*(?:<section begin="[^"<>\n]*" ?/>)?[ \t]*\{\{(?:C|c|center)\|\{\{(?:x-larger|larger)\|'
    r"(?P<b>''')?(?P<t>" + _KM_TITLE + r")(?(b)''')\}\}\}\}[ \t]*$")
KM_SECTION = re.compile(r'<section (?:begin|end)="[^"<>\n]*" ?/>')
KM_ORNAMENT = re.compile(r'(?m)^[ \t]*\{\{C\|→♦← \}\}[ \t]*$')
KM_DHR = re.compile(r'(?m)^[ \t]*\{\{dhr(?:\|[0-9.]+em)?\}\}[ \t]*$')
# The moral: {{smaller|M}}, or {{c|{{smaller|M}}}}, as a whole line that opens a block (start of the text, after a
# blank line, or after {{gap}}). Inline {{smaller|…}} is left alone and stays UNKNOWN_MARKUP.
KM_MORAL = re.compile(
    r'(?m)^(?P<gap>\{\{gap\}\})?(?:\{\{smaller\|(?P<m>[^{}|<>\n\[\]]+?)\}\}'
    r'|\{\{(?:c|C|center)\|\{\{smaller\|(?P<cm>[^{}|<>\n\[\]]+?)\}\}\}\})[ \t]*$')
# {{Block center|<poem>{{smaller|…}}</poem>}} (scan 25): one verse block, smaller removed.
KM_SMALL_POEM = re.compile(r'\{\{Block center\|<poem>\{\{smaller\|\s*([^{}<>]*?)\s*\}\}</poem>\}\}')


def _km_moral(match):
    before = match.string[:match.start()]
    if not (match.group('gap') or before.endswith('\n\n') or not before.strip()):
        return match.group(0)
    return '{{gap}}' + (match.group('m') or match.group('cm')).strip() + '\n\n'


def kathamala_rewrite(text):
    text = KM_SECTION.sub('', text)
    text = KM_ORNAMENT.sub('', text)
    text = text.replace('{{ফাঁক}}', '{{gap}}')
    text = KM_SMALL_POEM.sub(lambda m: '{{Block center|<poem>' + m.group(1) + '</poem>}}', text)
    text = KM_MORAL.sub(_km_moral, text)
    return KM_DHR.sub('{{gap}}', text)


PROFILES = {
    'kathamala-1877': Profile(heading=KM_HEADING, header=None, rewrite=kathamala_rewrite, figures=False),
}
