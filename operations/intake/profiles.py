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
- figure: finds each figure line (group `page` is the printed page in the file name, `pre` what stays of the line),
  or None. A figure belongs to the next heading on the same page.
- italics: body italics dropped by `rewrite`, counted per unit for the review notes (C7), or None.
- review_notes: notes this profile adds to every volume's clearance draft.
"""
import re
from typing import Callable, NamedTuple, Optional


class Profile(NamedTuple):
    heading: re.Pattern
    header: Optional[re.Pattern]
    rewrite: Callable[[str], str]
    figures: bool
    figure: Optional[re.Pattern] = None
    italics: Optional[re.Pattern] = None
    review_notes: tuple = ()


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


# Townsend, Three Hundred Æsop's Fables (Routledge printing), en.wikisource. Headings are capitals inside {{c|…}},
# {{center|…}} or {{C|…}}, usually in italics, with the full stop inside or outside the italics or missing, and once
# with a stray trailing pipe (scan 96); a bare italic line ''T''. is also a heading (scan 37, ruling F6). A title may
# start with any word (HERCULES AND THE WAGGONER) and carry apostrophes (THE SHEPHERD'S BOY AND WOLF, THE FROGS'
# COMPLAINT AGAINST THE SUN). Each may follow a <section begin=…/> tag on its line.
_TS_TITLE = r"[A-ZÆ](?:[A-ZÆ ,'\-]*[A-ZÆ'])?"
TS_HEADING = re.compile(
    r'(?m)^[ \t]*(?:<section begin="[^"<>\n]*" ?/>)?[ \t]*'
    r"(?:(?P<open>\{\{(?:c|center|C)\|)|(?=''))(?P<i>'')?(?P<t>" + _TS_TITLE + r")\.?(?(i)'')\.?(?(open)\|?\}\})"
    r'[ \t]*$')
# Scan 37 opens the book with a centred block: THE / FABLES OF ÆSOP. / two rules / the first figure / the first
# heading. The block is dropped; the figure and the heading inside it stay.
TS_HEADER = re.compile(
    r"\{\{center\|THE\s*\{\{larger\|FABLES OF ÆSOP\.\}\}\s*\{\{rule\|5em\}\}\s*\{\{rule\|5em\}\}\s*"
    r"(?P<keep>\[\[File:Page 31 illustration to Three hundred Aesop's fables \(Townshend\)\.png\|frameless\|alt=\]\]"
    r"\s*''THE LION AND THE MOUSE''\.)\}\}")
# Weir's engravings: 43 files are named (Townshend), 7 (Townsend) (ruling F5).
TS_FIGURE = re.compile(
    r'(?m)^(?P<pre>[ \t]*(?:<section begin="[^"<>\n]*" ?/>)?[ \t]*)'
    r"\[\[File:Page (?P<page>\d+) illustration to Three hundred Aesop's fables \((?:Townshend|Townsend)\)\.png"
    r'(?:\|[^\[\]\n]*)?\]\][ \t]*$')
TS_SECTION = re.compile(r'<section (?:begin|end)="[^"<>\n]*" ?/>')
TS_INCLUDEONLY = re.compile(r'<includeonly>.*?</includeonly>', re.S)
_TS_ARG = r'([^{}|<>\n\[\]]+)'
TS_INLINE = re.compile(r'\{\{(?:sc|Sc|small-caps|smaller|sp)\|' + _TS_ARG + r'\}\}')
# A word split over a page break: {{hws|a|ab}} ends one page and {{hwe|b|ab}} opens the next. The start becomes `a-`
# so the existing hyphen join gives `ab` with no space; the end becomes `b`.
TS_HWS = re.compile(r'\{\{(?:hws|hyphenated word start)\|' + _TS_ARG + r'\|' + _TS_ARG + r'\}\}(?=\s*\Z)')
TS_HWE = re.compile(r'\A(\s*)\{\{(?:hwe|hyphenated word end)\|' + _TS_ARG + r'\|' + _TS_ARG + r'\}\}')
TS_ITALIC = re.compile(r"(?<!')''([^'{}<>\[\]|\n]+)''(?!')")


def _ts_hws(match):
    part, word = match.group(1), match.group(2)
    return part + '-' if word.startswith(part) else match.group(0)


def _ts_hwe(match):
    part, word = match.group(2), match.group(3)
    return match.group(1) + part if word.rstrip('.,;:!?').endswith(part) else match.group(0)


def townsend_rewrite(text):
    text = TS_INCLUDEONLY.sub('', text)
    text = TS_SECTION.sub('', text)
    text = text.replace('{{nopt}}', '{{nop}}')
    text = TS_INLINE.sub(r'\1', text)
    text = TS_ITALIC.sub(r'\1', text)
    text = TS_HWS.sub(_ts_hws, text.rstrip())
    return TS_HWE.sub(_ts_hwe, text)


TS_NOTES = (
    'Title case (C6): the printed headings are set in capitals; each title takes its letter case from the Wikisource '
    'contents and must equal the printed heading ignoring case, italics and the final full stop. Where the printed '
    'heading differs from the contents, the printed heading wins (C5, ruling F4) through a reasoned title override; '
    'there are more than the one (#208) the design expected, each listed below for this volume.',
    'Not included (C8), Townsend: the Preface, the Life of Æsop and the printed index; the List of Illustrations is '
    'read only to check that each figure sits with its fable.',
)

PROFILES = {
    'kathamala-1877': Profile(heading=KM_HEADING, header=None, rewrite=kathamala_rewrite, figures=False),
    'townsend-routledge': Profile(heading=TS_HEADING, header=TS_HEADER, rewrite=townsend_rewrite, figures=True,
                                  figure=TS_FIGURE, italics=TS_ITALIC, review_notes=TS_NOTES),
}
