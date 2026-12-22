"""Draft contract v5 of earth-stops from frozen v4 (never edits v4). Run from the repository root.
   python3 production/audiovisual/earth-stops/prove/make_contract_v5.py --at $(date -u +%Y-%m-%dT%H:%M:%SZ) [--write] [--out PATH]
Version 5 (22 December 2026): two narration sentences change on the owner's choices of wording (amendments of 22 December,
sections X and AI): the day-length sentence of passage 12 (shot 60) and the field-origin sentence of passage 8 (shot 37). Contract v4
names the old wording and the old figures as required on-screen content, so the rows that name them change: scene es09 (the
plain text line of shot 37 and the order of the picture on shots 37 and 38), scene es14 (the bar of shot 60, its source line,
and the 1820 timeline, which goes), and the script the fact rows bind (v7.7 for v7.5). Every other part of v4 is asserted
equal. No scorecard figure, gate, budget figure, rejection criterion or pass mark of a requirement changes. The draft is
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
# PROVISIONAL until the freeze (see contract-v5-read-request-20261222.md, part C): the script and its checker, the date and
# counts the checker records, and the ledger rows the two passages of R-A5 cite. script-v7.7.md is still marked PROPOSED on
# 22 December 2026; check-script-v7.7.py passes on it, the 2015 figure is row F-42 with arithmetic A2.21, the later years
# are row F-44 with A2.22 (class D) and the field-origin sentence cites row F-43. Contract row R-A3 is not met for F-42 and
# F-44 (one institution); the change that would settle it is proposed in the change record and is NOT made here.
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
    "years is kept apart from the 2015 bar, uses only the values of ledger row F-44, names them as 2020 to 2025 and is never "
    "shown as the present day")
assert len(es14['must_not_show']) == 8
es14['must_not_show'].append(
    "On shot 60: a bar labelled 'about 2 ms' or drawn to 2 on the axis, a timeline, a mark or any text for the year 1820 "
    "('since around 1820'), or the text 'not exactly 86,400 s' (the 2015 figure is about 1.3 ms, and the film says nothing "
    "about since when the day had not equalled 86,400 s)")

# 5. one new note (nothing of v4's is replaced) and supersedes
v5['notes'] = v5['notes'] + [
    ("The two narration corrections (version 5). Authority: the owner's choices of 22 December 2026 in " + AM + " sections X and AI: "
     "for the day-length line '" + X_DAY + "' (section AI) and for the magnetic-field line '" + X_FIELD + "' (section X). Those two short answers "
     "are the owner's own words; the sentences are the options' wording as section X records it for the field line and section AI for the day-length line. Day length: '" + NEW_DAY +
     ".' replaces '" + OLD_DAY + ".' Field origin: '" + NEW_FIELD + ".' replaces '" + OLD_FIELD + ".' The same file, "
     "section V: '" + V_VERIFY + "' and '" + V_SHOW + "' The choices are editorial. The factual verification is a separate "
     "record, " + REVIEW + " (sha256 " + REVIEW_SHA + "), written by the drafter of the adopted field-origin line and therefore not an independent read: the 2015 mean excess of "
     "the day is 1.2562 ms from the US Naval Observatory's Delta T file read first-hand (67.6439 s and 68.1024 s), which "
     "rounds to 1.3 ms and not to 2; the statement that the day has not been exactly 86,400 s since around 1820 is not "
     "supported by the measured series and is dropped; the field-origin sentence is carried in every part by two NASA "
     "pages read first-hand. Pages of the US Geological Survey and of NOAA answered 403 and were not read, so nothing in "
     "this version rests on them and no credit names them. The independent read of the field-origin sentence and of the 2015 "
     "figure is docs/media-studio/direction/earth/v6-independent-review-20261222.md, part 1; the added clause about later "
     "years (ledger row F-44, arithmetic A2.22) has had no independent read, the R-A7 and R-A5 reads on script v7.7 are owed, "
     "and contract row R-A3, which is unchanged, is not met for F-42 and F-44. It is not a rights clearance and not an acceptance of any "
     "take or shot. What changed against version 4, in full: (1) the script named (v7.7 for v7.5, with its checker and its "
     "recorded count of 1,362 spoken words; the day-length sentence stays at 26 words and the field-origin sentence goes "
     "from 16 to 19; the class counts move from S 17, D 22 to S 16, D 23 because the day-length figure is derived "
     "from two Delta T values, ledger row F-42 and arithmetic A2.21) in audience.source, R-CLASSES, R-A1, R-A2, R-A5 and R-C4; (2) R-A5 lists the ledger rows its "
     "two passages cite in script v7.7 (F-18.5 leaves with the sentence that cited it and F-43, the NASA pages, joins); (3) scene es09, must_show item " +
     str(k9) + ": the plain text line of shot 37 is the new sentence, and the picture of shots 37 and 38 must show flow in "
     "the liquid outer core, then electric currents, then the field, in that order, as cause and effect; must_not_show "
     "item " + str(n9) + " keeps its prohibition word for word and its bracket describes the new line; (4) scene es14, "
     "must_show item " + str(k14) + ": the bar of shot 60 is drawn to 1.3 and labelled 'about 1.3 ms', it has a source "
     "line, and the mark 'since around 1820' is no longer asked for; a new must_not_show item forbids the old bar, a "
     "timeline, the year 1820 and 'not exactly 86,400 s' on shot 60. Unchanged, word for word: every reference row, the "
     "production prompt, the promise, the journey, every rejection criterion, every gate, the scorecard (threshold 90, "
     "dimension floor 80 per cent, the six weights), the budget, the thirteen other scenes, and the thirty-eight other "
     "requirement rows; the per-century chart of shot 63 (es14 must_show item 4: 1.78 and 1.09 ms per century) and "
     "must_not_show item 1 of es14 (the two charts never presented as one measurement) are untouched, so the long-term "
     "rate stays a separate measurement from the 2015 excess. No pass mark of any row changes: the fields named "
     "'threshold' in R-CLASSES and R-A5 differ from version 4 only in the script they name, the date, the word count and "
     "class counts of the recorded count, and the list of cited rows; what a result is measured against (zero class X sentences, zero "
     "warning tags, every sentence of the two passages stating its limit or found SUPPORTED) is word for word the same. Not done, because it would make a row easier to pass: R-E5 is not widened "
     "to let the source line of shot 60 name an agency on screen (the full reference, which names the US Naval "
     "Observatory and the IERS Rapid Service/Prediction Center, belongs in the description, as R-E5 allows and R-F3 "
     "asks); the ban on field lines in es09 is not lifted for shots 37 and 38; no tolerance is added for the retimed "
     "shots. Provisional until the freeze, and to be checked by the independent reader: script-v7.7.md is still a "
     "proposal; the class of the day-length sentence (recorded D) and the ledger rows for the 2015 mean and the "
     "field-origin pages. The narration this draft is written against is master v7 (audio sha256 "
     "e8040f400b4327772896d8f1ab071928ec1512b29533f3e234e814ce4cb51bb7, record voice/narration-master-v7.json sha256 "
     "8da693a181b542e6438a89eb6ab0e82ef05d4f0e0682ca18ded0ebfe948f0837), laid by timing/timing-v7.json (sha256 "
     "0eaf4895c05f99fde979d00dae9a10a0752f3e6be2ff549326805ebdf0cc6207), 12,879 frames at 24 per second; both are PROPOSED. "
     "The plan of the three shots under "
     "this version is a plan amendment still to be written; where it and this contract differ, the contract wins.")]
v5['supersedes'] = {"version": 4, "sha256": v4['frozen']['sha256'],  # the frozen content hash, as v4 named v3
                    "reason": ("Two narration sentences of the Earth flagship change on the owner's choices of wording of 22 "
                               "December 2026 (" + AM + " sections X and AI): the day-length sentence of passage 12 now gives the "
                               "2015 average as about 1.3 milliseconds, adds that several years since averaged slightly shorter and drops the statement about 1820, and the "
                               "field-origin sentence of passage 8 now says that flowing liquid iron drives electric "
                               "currents which make most of the field. Version 4 names the old sentence and the old "
                               "figures as required on-screen content of shots 37 and 60, so version 5 changes scenes "
                               "es09 and es14 and names script v7.7 in the fact rows. No pass mark, gate, scorecard "
                               "figure, budget figure or rejection criterion changes, and nothing is lowered."),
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
    assert (old_s[sid] == new_s[sid]) == (sid not in ('es09', 'es14')), sid
for sid in ('es09', 'es14'):
    assert old_s[sid]['expectation'] == new_s[sid]['expectation'] and set(old_s[sid]) == set(new_s[sid])
assert [i for i, (a, b) in enumerate(zip(old_s['es09']['must_show'], new_s['es09']['must_show'])) if a != b] == [k9]
assert len(old_s['es09']['must_show']) == len(new_s['es09']['must_show'])
assert [i for i, (a, b) in enumerate(zip(old_s['es09']['must_not_show'], new_s['es09']['must_not_show'])) if a != b] == [n9]
assert len(old_s['es09']['must_not_show']) == len(new_s['es09']['must_not_show'])
assert [i for i, (a, b) in enumerate(zip(old_s['es14']['must_show'], new_s['es14']['must_show'])) if a != b] == [k14]
assert len(old_s['es14']['must_show']) == len(new_s['es14']['must_show'])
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
out = json.dumps(v5, ensure_ascii=False, indent=1) + '\n'
assert raw.decode('utf-8').startswith('{\n "'), 'v4 formatting is not indent 1'
print('changed paths:'); [print(' ', p) for p in changed]
print('v4 file sha256 (bytes):', hashlib.sha256(raw).hexdigest(), '| frozen content hash named in supersedes:', v4['frozen']['sha256'])
if '--write' in sys.argv:
    target = sys.argv[sys.argv.index('--out') + 1] if '--out' in sys.argv else dst
    open(target, 'w', encoding='utf-8').write(out); print('written', target)
