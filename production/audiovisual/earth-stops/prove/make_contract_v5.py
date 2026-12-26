"""Draft contract v5 of earth-stops from frozen v4 (never edits v4). Run from the repository root.
   python3 production/audiovisual/earth-stops/prove/make_contract_v5.py --at $(date -u +%Y-%m-%dT%H:%M:%SZ) [--write] [--out PATH]
Version 5 (22 December 2026): two narration sentences change on the owner's choices of wording (amendments of 22 December,
sections X and AI): the day-length sentence of passage 12 (shot 60) and the field-origin sentence of passage 8 (shot 37). Contract v4
names the old wording and the old figures as required on-screen content, so the rows that name them change: scene es09 (the
plain text line of shot 37 and the order of the picture on shots 37 and 38), scene es14 (the bar of shot 60, its source line,
and the 1820 timeline, which goes), and the script the fact rows bind (v7.7 for v7.5). After the independent read
(contract-v5-read-20261222.md) six picture rows also change to the corner tags and the caption of the clips accepted as clips
(section 6 below: es01, es02, es14, es15). The authority for those six is owner section AN (22 December 2026). Every other part of v4 is asserted equal. No scorecard figure, gate, budget figure, rejection criterion or pass mark of a requirement changes. The draft is
not frozen here."""
import json, sys, hashlib, copy
src = 'production/audiovisual/earth-stops/prove/contract-v4.json'
dst = 'production/audiovisual/earth-stops/prove/contract-v5.json'
at = sys.argv[sys.argv.index('--at') + 1]
raw = open(src, 'rb').read()
v4 = json.loads(raw)
v5 = copy.deepcopy(v4)
v5.pop('frozen', None)
v5['version'] = 5

AM = "docs/media-studio/OWNER_AMENDMENTS_20261222.md"
REVIEW = "docs/media-studio/direction/earth/science-corrections-review-20261222.md"
READ = "production/audiovisual/earth-stops/prove/contract-v5-read-20261222.md"
V6READ = "docs/media-studio/direction/earth/v6-independent-review-20261222.md"
SCRIPT_STATUS = "docs/media-studio/flagship/earth-stops/script-v7.7-status-20261222.md"
# The reader's exact sentence on the script's title (contract-v5-read-20261222.md, re-read, "The script's title").
SCRIPT_SHA = "c43fea7908e2a3b6bae604a26c39f3cc52ee5496a2373f628900686dd4fd07e0"
SCRIPT_STATUS_SHA = "2f4c0418eb4f189273d01feba8d7f73e6a8a417c80ca4b56d7fa1bcc2fcb03db"
assert hashlib.sha256(open('docs/media-studio/flagship/earth-stops/script-v7.7.md', 'rb').read()).hexdigest() == SCRIPT_SHA, 'script v7.7 changed'
assert hashlib.sha256(open(SCRIPT_STATUS, 'rb').read()).hexdigest() == SCRIPT_STATUS_SHA, 'the script status file changed'
SCRIPT_SENTENCE = ('The narration text of this version is script-v7.7.md with sha256 ' + SCRIPT_SHA +
                   "; that file's title and front matter still call it PROPOSED because other records bind its bytes, and its status is the one in " +
                   SCRIPT_STATUS + " (sha256 " + SCRIPT_STATUS_SHA +
                   '): adopted as the text this version is written against, with factual verification of the whole script (R-A5, R-A7), originality, ownership and legal clearance still open.')
PLAN11 = "docs/media-studio/flagship/earth-stops/direction-manifest-v4-amendment-11-20261222.md"
PLAN11_SHA = "86b94fca8bd44be898d194a4d82edde4d958ac18e0b963ac15652acdc8401537"
assert hashlib.sha256(open(PLAN11, 'rb').read()).hexdigest() == PLAN11_SHA, 'plan amendment 11 changed: read it again, then update PLAN11_SHA'
REVIEW_SHA = "366e7d8420343fee2e4247a6e39e7c5f26f769853a19b8c16c3756c7973ae3ca"
# The owner's own words (sections X and V of the amendments file of 22 December 2026), word for word.
X_DAY = "Longer line (Recommended)"   # section AI, which replaced section X for this sentence
X_FIELD = "Reviewer's line (Recommended)"
V_SHOW = "Ensure visuals demonstrate the explanation instead of simply decorating the narration."
V_VERIFY = "Verify the attached science corrections against authoritative sources and the actual recorded narration before adoption."
OWNER_QUOTES = [X_DAY, X_FIELD, V_SHOW, V_VERIFY]
# The two sentences, as sections X and AI record them (the option the owner chose; not sentences the owner wrote).
OLD_FIELD = "Earth's field comes from its fast spin together with a core of molten iron and nickel"
NEW_FIELD = "Liquid iron flowing in Earth's outer core drives electric currents, and those currents make most of our magnetic field"
OLD_DAY = ("By 2015 the average day was about two milliseconds longer than 86,400 seconds, and scientists estimate it has not "
           "been exactly 86,400 seconds since around 1820")
NEW_DAY = ("In 2015 the average day was about 1.3 milliseconds longer than 86,400 seconds, "
           "but in several years since then it has averaged slightly shorter than that")
# The script and its checker, the date and counts the checker records, and the ledger rows the two passages of R-A5 cite. The
# 2015 figure is row F-42 with arithmetic A2.21, the later years are row F-44 with A2.22 (class D) and the field-origin sentence
# cites row F-43. The principal's exception for F-42 and F-44 under R-A3 is recorded in sources.md, pass 13; R-A3 is unchanged.
SCRIPT_OLD, SCRIPT_NEW = "v7.5", "v7.7"
COUNT_DATE_OLD, COUNT_DATE_NEW = "18 December 2026", "22 December 2026"
WORDS_OLD, WORDS_NEW = "1,359 spoken words", "1,362 spoken words"
CLASSES_OLD, CLASSES_NEW = "(S 17, D 22, P 12, M 2)", "(S 16, D 23, P 12, M 2)"   # the day-length sentence: S to D
A5_ROWS_OLD = "F-17.4, F-17.5, F-17.6, P-04, F-18.3, F-18.4, F-18.5, F-19.2, F-19.3, F-34, F-20.2, F-20.5"
A5_ROWS_NEW = "F-17.4, F-17.5, F-17.6, P-04, F-18.3, F-18.4, F-43, F-19.2, F-19.3, F-34, F-20.2, F-20.5"
WORKING_SOURCE_LINE = "source: measured record of Earth's rotation, Delta T series; full reference in the description"

# 1. the script the fact rows bind (as version 3 did for v7.3 to v7.5): names, checker, date and word count; nothing else
changed_script = []
def walk(o, path=''):
    if isinstance(o, dict):
        for k in list(o):
            o[k] = walk(o[k], path + '/' + k)
        return o
    if isinstance(o, list):
        return [walk(x, path + '/%s' % (x.get('id') or x.get('scene') if isinstance(x, dict) else i)) for i, x in enumerate(o)]
    if isinstance(o, str):
        n = (o.replace('script-' + SCRIPT_OLD + '.md', 'script-' + SCRIPT_NEW + '.md')
              .replace('check-script-' + SCRIPT_OLD + '.py', 'check-script-' + SCRIPT_NEW + '.py')
              .replace('script ' + SCRIPT_OLD, 'script ' + SCRIPT_NEW)
              .replace('for ' + SCRIPT_OLD + ' on ' + COUNT_DATE_OLD, 'for ' + SCRIPT_NEW + ' on ' + COUNT_DATE_NEW)
              .replace(WORDS_OLD, WORDS_NEW)
              .replace(CLASSES_OLD, CLASSES_NEW))
        if n != o:
            changed_script.append(path)
        return n
    return o
keep = {k: v5[k] for k in ('notes', 'supersedes')}   # version 4's own history is not rewritten
v5['notes'], v5['supersedes'] = [], {}
walk(v5)
v5.update(keep)
assert changed_script == ['/audience/source', '/requirements/R-CLASSES/threshold', '/requirements/R-CLASSES/procedure',
                          '/requirements/R-A1/procedure', '/requirements/R-A2/procedure', '/requirements/R-A5/threshold',
                          '/requirements/R-C4/text'], changed_script

reqs = v5['requirements']
def row(rid):
    return [r for r in reqs if r['id'] == rid][0]

# 2. R-A5: the ledger rows its two passages cite (the field-origin sentence no longer cites F-18.5 in script v7.7)
a5 = row('R-A5')
assert a5['threshold'].count(A5_ROWS_OLD) == 1
a5['threshold'] = a5['threshold'].replace(A5_ROWS_OLD, A5_ROWS_NEW)

def scene(sid):
    return [s for s in v5['scenes'] if s['scene'] == sid][0]

# 3. scene es09 (shots 37 and 38): the plain text line, and the picture in the order the line says it
es09 = scene('es09')
old_line = ("The plain text line '" + OLD_FIELD + "', not set as a quotation and with no speaker named, and a cross-section "
            "inset captioned 'schematic, not to scale', then the cross-section with spin arrow, liquid iron and convection "
            "columns along the axis")
k9 = es09['must_show'].index(old_line)
es09['must_show'][k9] = (
    "The plain text line '" + NEW_FIELD + "', not set as a quotation and with no speaker named, and a cross-section "
    "inset captioned 'schematic, not to scale', then the cross-section with spin arrow, liquid iron and convection "
    "columns along the axis; and the picture of shots 37 and 38 shows what that line says, in the order the narration says "
    "it and as cause and effect, not as labels laid over an unchanged picture: (1) first the flow: the liquid outer core of "
    "the cross-section drawn as liquid, set apart from the inner core, with motion that can be seen inside it; (2) then the "
    "electric currents: drawn in the outer core, where the flow is, labelled 'electric currents', and appearing only after "
    "the flow is seen moving; (3) then the field: named by the label 'magnetic field', appearing only after the currents; "
    "each of the three comes in at the words that name it, under the plan's cue rule, none comes in before the one it "
    "follows, and the flow and the currents are still on screen when the field is named; the field is shown by its label "
    "and by no field lines (must_not_show item 0 of this scene is unchanged); across the cut from shot 37 to shot 38 the "
    "outer core stays liquid and moving, so shot 38 does not open on an empty or a still core (owner, 22 December 2026, " +
    AM + " section V: '" + V_SHOW + "'; the line is the wording the owner chose with '" + X_FIELD + "', section X)")
old_not = "A claim that rotation alone creates the field (the line names the spin and the molten core together)"
n9 = es09['must_not_show'].index(old_not)
es09['must_not_show'][n9] = ("A claim that rotation alone creates the field (the line names the flow in the liquid outer core "
                             "and the electric currents it drives; what rotation does is said by the next sentence, on the "
                             "columns)")

# 4. scene es14 (shot 60): the bar, its source line, and no timeline
es14 = scene('es14')
old_bar = ("The amber chart with axis 'excess over 86,400 s, milliseconds' from 0 to 3, one bar 'about 2 ms', the note 'zoomed: "
           "only the excess is plotted, the whole day is 86,400 s' and the marks '2015' and 'since around 1820'")
k14 = es14['must_show'].index(old_bar)
es14['must_show'][k14] = (
    "The amber chart with axis 'excess over 86,400 s, milliseconds' from 0 to 3, one bar drawn to 1.3 on that axis and "
    "labelled 'about 1.3 ms' (the rounded figure the narration speaks), the note 'zoomed: only the excess is plotted, the whole day is 86,400 s', the mark '2015', and "
    "a source line for the bar, on screen from the frame the bar's label is complete to the shot's last frame, at no less "
    "than the 'Source and credit' size of look-spec-v1.md section 4, readable at 480 x 270 and never covered, which says "
    "that the figure comes from the measured record of Earth's rotation and that the full reference is in the description "
    "(the working string is '" + WORKING_SOURCE_LINE + "'; the exact string is set in the shot spec and in the plan "
    "amendment that carries shot 60 under this version, and no later string may say less); under R-E5, which is unchanged, "
    "the line names no agency on screen; the bar is the average of the year 2015 alone: it carries no other year, and it is "
    "not joined to the per-century chart of shot 63 by an arrow, a sum or a shared axis; the mark '2015' stays for as long "
    "as the bar is on screen, and never only in the corner tag; the sentence the owner chose with '" + X_DAY + "' (" + AM +
    " section AI) goes on to say that several years since then averaged slightly shorter, and anything drawn for those "
    "years stands clear of the 2015 bar as its own labelled group (it may share the axis's zero line), is drawn at the bar's own "
    "scale and so hangs below zero, uses only the values of ledger row F-44, names them as 2020 to 2025 and is never "
    "shown as the present day")
assert len(es14['must_not_show']) == 8
es14['must_not_show'].append(
    "On shot 60: a bar labelled 'about 2 ms' or drawn to 2 on the axis, a timeline that starts at or marks the year 1820, a mark or any text for the year 1820 "
    "('since around 1820'), or the text 'not exactly 86,400 s' (the 2015 figure is about 1.3 ms, and the film says nothing "
    "about since when the day had not equalled 86,400 s)")

# 6. six rows that follow the clips accepted as clips on 22 December 2026. AUTHORITY: owner section AN, 22 December
# 2026, the answer to the freeze request that named them. The new texts are the independent reader's (contract-v5-read-20261222.md,
# section 1a and 1c), word for word, except es02 must_show 0: the reader wrote "half a second" and the principal ruled "one
# second", so that the row does not turn on which of two measurements of the sky's rest is used. (scene, list, index, v4 text, v5 text)
AN_QUESTION = 'Do you approve freezing Earth contract v5 with changes 1 to 7, including the new corner tags on shots 02, 03, 04, 60 and 65 and the "Earth held still" caption on shot 03 only?'
AN_ANSWER = 'Approve freeze v5'
AN_TEXT = open('docs/media-studio/OWNER_AMENDMENTS_20261222.md', encoding='utf-8').read()
assert '\n' + AN_QUESTION + '\n' in AN_TEXT and '\n' + AN_ANSWER + '\n' in AN_TEXT, 'section AN is not in the amendments file word for word'
APPROVED_AN = [
    ('es14', 'must_show', 5, "The corner tag 'Today' on every shot (59 to 63)",
     "The corner tag 'Today' on shots 59 and 61 to 63, and the corner tag 'In 2015' on shot 60, on every frame of its shot (on "
     "shot 60 the tag names the year the bar measures; the later years carry their own label)"),
    ('es01', 'must_show', 6, "The case tag for shot 02 reads 'Case 1: the ground stops'; shot 01 reads 'Today'",
     "Shot 01 reads 'Today', and that tag stays on shot 02 while the ground still turns and leaves as the ground stops; after "
     "the stop shot 02 carries no corner tag, and the labels 'ground: stopped' and 'air and sea: still moving east' say what "
     "the picture shows"),
    ('es02', 'must_show', 4, "The case tag on both shots reads 'Today'",
     "The corner tag on both shots reads 'The question', whole by frame 6 of shot 03 and from the first frame of shot 04, and "
     "stays to the end of each shot"),
    ('es02', 'must_show', 0, "The stopped globe with the caption 'Earth held still for the question'",
     "Shot 03: the stopped globe with the caption 'Earth held still for the question', on screen from no later than one "
     "second after the sky behind it has come to rest to the shot's last frame; shot 04, where two of the three small Earths "
     "turn, does not carry that caption"),
    ('es15', 'must_show', 3, "The corner tag 'Today' on shots 64 and 65",
     "The corner tag 'Today' on shot 64, which leaves with shot 64's picture in the dissolve; shot 65, the credits card, "
     "carries no corner tag of its own"),
    ('es15', 'must_not_show', 5, "A corner tag that names a case other than the one the picture shows, or a shot with no corner tag",
     "A corner tag that names a case other than the one the picture shows, or a shot with no corner tag, the credits card of "
     "shot 65 alone excepted"),
]
for sid_, key_, i_, old_, new_ in APPROVED_AN:
    assert scene(sid_)[key_][i_] == old_, (sid_, key_, i_)
    scene(sid_)[key_][i_] = new_

# 7. one new note (nothing of v4's is replaced) and supersedes. Both must stay true once the file is frozen.
v5['notes'] = v5['notes'] + [
    ("Version 5: the two narration corrections and the opening, shot 60 and ending tags. Authority for the narration: the owner's "
     "choices of 22 December 2026 in " + AM + " sections X and AI: "
     "for the day-length line '" + X_DAY + "' (section AI) and for the magnetic-field line '" + X_FIELD + "' (section X). Those two short answers "
     "are the owner's own words; the sentences are the options' wording as section X records it for the field line and section AI for the day-length line. Day length: '" + NEW_DAY +
     ".' replaces '" + OLD_DAY + ".' Field origin: '" + NEW_FIELD + ".' replaces '" + OLD_FIELD + ".' The same file, "
     "section V: '" + V_VERIFY + "' and '" + V_SHOW + "' The choices are editorial. The first factual check is a separate "
     "record, " + REVIEW + " (sha256 " + REVIEW_SHA + "), written by the drafter of the adopted field-origin line and therefore not an independent read: the 2015 mean excess of "
     "the day is 1.2562 ms from the US Naval Observatory's Delta T file read first-hand (67.6439 s and 68.1024 s), which "
     "rounds to 1.3 ms and not to 2; the statement that the day has not been exactly 86,400 s since around 1820 is not "
     "supported by the measured series and is dropped; the field-origin sentence is carried in every part by two NASA "
     "pages read first-hand. Pages of the US Geological Survey and of NOAA answered 403 and were not read, so nothing in "
     "this version rests on them and no credit names them. "
     "What has been read independently: the field-origin sentence and the 2015 figure, at first hand (" + V6READ + ", part 1: both "
     "SUPPORTED); the facts of the clause on later years, in the same review, which computed the annual means of 2016 to 2025 "
     "from the first-hand Delta T file and found them at or below zero in each year from 2020 to 2025; the wording of that "
     "clause, by the reader of this contract's draft (" + READ + "), who found it supported by ledger row F-44 and arithmetic "
     "A2.22 by recomputing from the ledger and did not open the source; and that draft as a whole, by the same reader, whose "
     "verdict was FREEZE AFTER FIXES. The same reader then re-read the fixes made after that read (same file, 'Re-read of the fixes') and wrote "
     "READY FOR THE OWNER'S FREEZE WORDS. What had not been read independently when this note was written: the few sentences added after the "
     "re-read (the script's status, the owner's approval in section AN, this account of the reads), and script v7.7 as a whole under R-A7 "
     "and R-A5. Contract row R-A3 is unchanged: two independent first-hand sources for F-42 and F-44 are not on file; the "
     "principal's exception for those two rows is recorded in docs/media-studio/flagship/earth-stops/sources.md, pass 13, and "
     "whether it meets R-A3 is for that row's independent register review. This note is not a rights clearance and not an "
     "acceptance of any take or shot. What changed against version 4, in full: (1) the script named (v7.7 for v7.5, with its checker and its "
     "recorded count of 1,362 spoken words; the day-length sentence stays at 26 words and the field-origin sentence goes "
     "from 16 to 19; the class counts move from S 17, D 22 to S 16, D 23 because the day-length figure is derived "
     "from two Delta T values, ledger row F-42 and arithmetic A2.21) in audience.source, R-CLASSES, R-A1, R-A2, R-A5 and R-C4; (2) R-A5 lists the ledger rows its "
     "two passages cite in script v7.7 (F-18.5 leaves with the sentence that cited it and F-43, the NASA pages, joins); (3) scene es09, must_show item " +
     str(k9) + ": the plain text line of shot 37 is the new sentence, and the picture of shots 37 and 38 must show flow in "
     "the liquid outer core, then electric currents, then the field, in that order, as cause and effect; must_not_show "
     "item " + str(n9) + " keeps its prohibition word for word and its bracket describes the new line; (4) scene es14, "
     "must_show item " + str(k14) + ": the bar of shot 60 is drawn to 1.3 and labelled 'about 1.3 ms', it has a source "
     "line, the mark 'since around 1820' is no longer asked for, and later years may be drawn only as their own labelled group at "
     "the bar's own scale; a new must_not_show item forbids the old bar, a "
     "timeline that starts at or marks 1820, the year 1820 and 'not exactly 86,400 s' on shot 60; (5) the corner tags: es14 must_show item 5 ('In "
     "2015' on shot 60), es01 must_show item 6 (shot 02 keeps 'Today' until the ground stops and then has no tag), es02 "
     "must_show item 4 ('The question' on shots 03 and 04), es15 must_show item 3 and must_not_show item 5 (no tag on the "
     "credits card); (6) es02 must_show item 0: the caption 'Earth held still for the question' stands on shot 03, once its "
     "sky is at rest, and not on shot 04. The six rows of (5) and (6) rest on no sentence of sections X or AI; their "
     "authority is owner section AN of 22 December 2026 in " + AM + ". Asked '" + AN_QUESTION + "', the owner answered '" + AN_ANSWER +
     "'. That approval is of this contract's wording. It is not acceptance of the film, factual verification, rights clearance or "
     "permission to publish. Unchanged, word for word: every reference row, the "
     "production prompt, the promise, the journey, every rejection criterion, every gate, the scorecard (threshold 90, "
     "dimension floor 80 per cent, the six weights), the budget, the ten other scenes, and the thirty-eight other "
     "requirement rows; the per-century chart of shot 63 (es14 must_show item 4: 1.78 and 1.09 ms per century) and "
     "must_not_show item 1 of es14 (the two charts never presented as one measurement) are untouched, so the long-term "
     "rate stays a separate measurement from the 2015 excess. No pass mark of any row changes: the fields named "
     "'threshold' in R-CLASSES and R-A5 differ from version 4 only in the script they name, the date, the word count and "
     "class counts of the recorded count, and the list of cited rows; what a result is measured against (zero class X sentences, zero "
     "warning tags, every sentence of the two passages stating its limit or found SUPPORTED) is word for word the same. Not done, because it would make a row easier to pass: R-E5 is not widened "
     "to let the source line of shot 60 name an agency on screen (the full reference, which names the US Naval "
     "Observatory and the IERS Rapid Service/Prediction Center, belongs in the description, as R-E5 allows and R-F3 "
     "asks); the ban on field lines in es09 is not lifted for shots 37 and 38; no tolerance is added for the retimed "
     "shots; R-A3 is not reworded. The plan of shots 02, 03, 04, 37, 38, 60 and 65 under this version is plan amendment 11, " + PLAN11 +
     " (sha256 " + PLAN11_SHA + "), which also adds the figures of shot 60 to the section of the plan that es14 must_not_show "
     "item 3 names; where it and this contract differ, the contract wins. R-D4 is unchanged; its paper count is out of date in the "
     "plan (42.9 per cent) and is recounted in that amendment as 36.66 per cent, 4,722 of 12,879 frames on timing v7, a paper count "
     "and not the master. " + SCRIPT_SENTENCE + " "
     "The narration this version is written against is master v7 (audio sha256 "
     "e8040f400b4327772896d8f1ab071928ec1512b29533f3e234e814ce4cb51bb7, record voice/narration-master-v7.json sha256 "
     "8da693a181b542e6438a89eb6ab0e82ef05d4f0e0682ca18ded0ebfe948f0837), laid by timing/timing-v7.json (sha256 "
     "0eaf4895c05f99fde979d00dae9a10a0752f3e6be2ff549326805ebdf0cc6207), 12,879 frames at 24 per second; both were PROPOSED "
     "when this note was written.")]
v5['supersedes'] = {"version": 4, "sha256": v4['frozen']['sha256'],  # the frozen content hash, as v4 named v3
                    "reason": ("Two narration sentences of the Earth flagship change on the owner's choices of wording of 22 "
                               "December 2026 (" + AM + " sections X and AI): the day-length sentence of passage 12 now gives the "
                               "2015 average as about 1.3 milliseconds, adds that several years since averaged slightly shorter and drops the statement about 1820, and the "
                               "field-origin sentence of passage 8 now says that flowing liquid iron drives electric "
                               "currents which make most of the field. Version 4 names the old sentence and the old "
                               "figures as required on-screen content of shots 37 and 60, so version 5 changes scenes "
                               "es09 and es14 and names script v7.7 in the fact rows. It also changes six rows of scenes es01, "
                               "es02, es14 and es15 to the corner tags and the caption of the revised clips of shots 02, 03, 04, "
                               "60 and 65; the authority for these six is owner section AN of the same file ('" + AN_ANSWER + "'). "
                               "Read independently: the field-origin sentence, the 2015 figure, the facts and the wording of the "
                               "clause on later years, and this version's draft and its fixes; not yet read when this was written: "
                               "script v7.7 as a whole (R-A7, R-A5). No pass mark, gate, scorecard "
                               "figure, budget figure or rejection criterion changes."),
                    "by": "root", "at": at}

# assertions: everything else equals v4
SAME_EXCEPT = {'version', 'audience', 'supersedes', 'notes', 'frozen', 'requirements', 'scenes'}
for key in set(v4) | set(v5):
    if key not in SAME_EXCEPT:
        assert key in v4 and key in v5 and v4[key] == v5[key], 'unexpected change in ' + key
assert {k for k in v4['audience'] if v4['audience'][k] != v5['audience'][k]} == {'source'} and set(v4['audience']) == set(v5['audience'])
assert v5['notes'][:len(v4['notes'])] == v4['notes'] and len(v5['notes']) == len(v4['notes']) + 1
old_r = {r['id']: r for r in v4['requirements']}
new_r = {r['id']: r for r in v5['requirements']}
assert [r['id'] for r in v5['requirements']] == [r['id'] for r in v4['requirements']], 'no row is added, removed or moved'
CHANGED_REQ = {'R-CLASSES': {'threshold', 'procedure'}, 'R-A1': {'procedure'}, 'R-A2': {'procedure'}, 'R-A5': {'threshold'},
               'R-C4': {'text'}}
for rid in old_r:
    fields = {f for f in set(old_r[rid]) | set(new_r[rid]) if old_r[rid].get(f) != new_r[rid].get(f)}
    assert fields == CHANGED_REQ.get(rid, set()), (rid, fields)
# in a changed field, the text outside the script naming and the R-A5 row list is character for character v4's
def back(s):
    return (s.replace('check-script-' + SCRIPT_NEW + '.py', 'check-script-' + SCRIPT_OLD + '.py')
             .replace('script-' + SCRIPT_NEW + '.md', 'script-' + SCRIPT_OLD + '.md')
             .replace('script ' + SCRIPT_NEW, 'script ' + SCRIPT_OLD)
             .replace('for ' + SCRIPT_NEW + ' on ' + COUNT_DATE_NEW, 'for ' + SCRIPT_OLD + ' on ' + COUNT_DATE_OLD)
             .replace(WORDS_NEW, WORDS_OLD).replace(CLASSES_NEW, CLASSES_OLD).replace(A5_ROWS_NEW, A5_ROWS_OLD))
for rid, fields in CHANGED_REQ.items():
    for f in fields:
        assert back(new_r[rid][f]) == old_r[rid][f], (rid, f)
assert back(v5['audience']['source']) == v4['audience']['source']
old_s = {s['scene']: s for s in v4['scenes']}
new_s = {s['scene']: s for s in v5['scenes']}
assert list(old_s) == list(new_s)
for sid in old_s:
    assert (old_s[sid] == new_s[sid]) == (sid not in ('es01', 'es02', 'es09', 'es14', 'es15')), sid
for sid in ('es01', 'es02', 'es09', 'es14', 'es15'):
    assert old_s[sid]['expectation'] == new_s[sid]['expectation'] and set(old_s[sid]) == set(new_s[sid])
CHANGED_ITEMS = {('es09', 'must_show'): {k9}, ('es09', 'must_not_show'): {n9}, ('es14', 'must_show'): {k14}}
for sid_, key_, i_, _, _ in APPROVED_AN:
    CHANGED_ITEMS.setdefault((sid_, key_), set()).add(i_)
for sid in ('es01', 'es02', 'es09', 'es14', 'es15'):
    for key_ in ('must_show', 'must_not_show'):
        o_, n_ = old_s[sid][key_], new_s[sid][key_]
        assert {i for i, (x, y) in enumerate(zip(o_, n_)) if x != y} == CHANGED_ITEMS.get((sid, key_), set()), (sid, key_)
        assert len(n_) == len(o_) + ((sid, key_) == ('es14', 'must_not_show')), (sid, key_)
assert new_s['es14']['must_not_show'][:8] == old_s['es14']['must_not_show'] and len(new_s['es14']['must_not_show']) == 9
# the old required content is gone from everything that binds (version 4's own history notes keep it, as history)
binding = json.dumps({k: v for k, v in v5.items() if k not in ('notes', 'supersedes')}, ensure_ascii=False)
for gone in (OLD_FIELD, "fast spin", "molten iron and nickel", "one bar 'about 2 ms'", "and the marks '2015' and 'since around 1820'",
             "script v7.5", "script-v7.5", "check-script-v7.5", "1,359"):
    assert gone not in binding, gone

changed = ['/version (4 -> 5)', '/frozen (removed: draft)', '/supersedes (version 4, reason, at)',
           '/notes/%d (added)' % (len(v5['notes']) - 1), '/audience/source (script named)']
for rid in new_r:
    changed += ['/requirements/%s/%s' % (rid, f) for f in sorted(CHANGED_REQ.get(rid, ()))]
changed += ['/scenes/es09/must_show/%d' % k9, '/scenes/es09/must_not_show/%d' % n9, '/scenes/es14/must_show/%d' % k14,
            '/scenes/es14/must_not_show/8 (added)']
changed += ["/scenes/%s/%s/%d (owner section AN)" % (a_[0], a_[1], a_[2]) for a_ in APPROVED_AN]
out = json.dumps(v5, ensure_ascii=False, indent=1) + '\n'
assert raw.decode('utf-8').startswith('{\n "'), 'v4 formatting is not indent 1'
print('changed paths:'); [print(' ', p) for p in changed]
print('v4 file sha256 (bytes):', hashlib.sha256(raw).hexdigest(), '| frozen content hash named in supersedes:', v4['frozen']['sha256'])
if '--write' in sys.argv:
    target = sys.argv[sys.argv.index('--out') + 1] if '--out' in sys.argv else dst
    open(target, 'w', encoding='utf-8').write(out); print('written', target)
