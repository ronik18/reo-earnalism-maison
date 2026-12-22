"""Tests of the v5 draft maker (it sits next to the maker, as test_contract_v4.py does).
   python3 -B -m pytest -p no:cacheprovider production/audiovisual/earth-stops/prove/test_contract_v5.py"""
import hashlib, json, os, re, subprocess, sys, tempfile, unittest
from pathlib import Path
REPO = Path(__file__).resolve().parents[4]
P = REPO / 'production/audiovisual/earth-stops/prove'
FLAG = REPO / 'docs/media-studio/flagship/earth-stops'
# The file under test: the real draft (or, after the freeze, the frozen file), or a copy named by V5_PATH. These tests never
# write the repository's contract-v5.json: the maker is always run with --out into a temporary folder.
V5 = Path(os.environ.get('V5_PATH') or P / 'contract-v5.json')
AMEND = REPO / 'docs/media-studio/OWNER_AMENDMENTS_20261222.md'
REVIEW = REPO / 'docs/media-studio/direction/earth/science-corrections-review-20261222.md'
REVIEW_SHA = '366e7d8420343fee2e4247a6e39e7c5f26f769853a19b8c16c3756c7973ae3ca'
V4_SHA = '2cf38001d1eb385caef7637b6897b0ccb22e406ce0f7d92c8150424f0775c247'           # the frozen file's bytes
V4_FROZEN = 'd1501cb7acea9aaea8564a6fc099e598aa92846c9cfcf4125e9c3a54edb021f3'        # its frozen content hash
OWNER_QUOTES = [
    "Longer line (Recommended)",
    "Reviewer's line (Recommended)",
    "Ensure visuals demonstrate the explanation instead of simply decorating the narration.",
    "Verify the attached science corrections against authoritative sources and the actual recorded narration before adoption."]
OLD_FIELD = "Earth's field comes from its fast spin together with a core of molten iron and nickel"
NEW_FIELD = "Liquid iron flowing in Earth's outer core drives electric currents, and those currents make most of our magnetic field"
NEW_DAY = "In 2015 the average day was about 1.3 milliseconds longer than 86,400 seconds, but in several years since then it has averaged slightly shorter than that"
CHANGED_REQ = {'R-CLASSES': {'threshold', 'procedure'}, 'R-A1': {'procedure'}, 'R-A2': {'procedure'}, 'R-A5': {'threshold'},
               'R-C4': {'text'}}
BINDING = [('check-script-v7.7.py', 'check-script-v7.5.py'), ('script-v7.7.md', 'script-v7.5.md'), ('script v7.7', 'script v7.5'),
           ('for v7.7 on 22 December 2026', 'for v7.5 on 18 December 2026'), ('1,362 spoken words', '1,359 spoken words'),
           ('(S 16, D 23, P 12, M 2)', '(S 17, D 22, P 12, M 2)'),   # the day-length sentence is derived (D)
           ('F-17.4, F-17.5, F-17.6, P-04, F-18.3, F-18.4, F-43, F-19.2, F-19.3, F-34, F-20.2, F-20.5',
            'F-17.4, F-17.5, F-17.6, P-04, F-18.3, F-18.4, F-18.5, F-19.2, F-19.3, F-34, F-20.2, F-20.5')]
# The six rows approved in owner section AN: (scene, list, index, v4 text, v5 text). The new texts are the independent reader's,
# except that the principal ruled 'one second' for the reader's 'half a second' in es02 must_show 0.
AN_QUESTION = 'Do you approve freezing Earth contract v5 with changes 1 to 7, including the new corner tags on shots 02, 03, 04, 60 and 65 and the "Earth held still" caption on shot 03 only?'
APPROVED_AN = [
    ('es01', 'must_show', 6, "The case tag for shot 02 reads 'Case 1: the ground stops'; shot 01 reads 'Today'",
     "Shot 01 reads 'Today', and that tag stays on shot 02 while the ground still turns and leaves as the ground stops; after the stop shot 02 carries no corner tag, and the labels 'ground: stopped' and 'air and sea: still moving east' say what the picture shows"),
    ('es02', 'must_show', 0, "The stopped globe with the caption 'Earth held still for the question'",
     "Shot 03: the stopped globe with the caption 'Earth held still for the question', on screen from no later than one second after the sky behind it has come to rest to the shot's last frame; shot 04, where two of the three small Earths turn, does not carry that caption"),
    ('es02', 'must_show', 4, "The case tag on both shots reads 'Today'",
     "The corner tag on both shots reads 'The question', whole by frame 6 of shot 03 and from the first frame of shot 04, and stays to the end of each shot"),
    ('es14', 'must_show', 5, "The corner tag 'Today' on every shot (59 to 63)",
     "The corner tag 'Today' on shots 59 and 61 to 63, and the corner tag 'In 2015' on shot 60, on every frame of its shot (on shot 60 the tag names the year the bar measures; the later years carry their own label)"),
    ('es15', 'must_show', 3, "The corner tag 'Today' on shots 64 and 65",
     "The corner tag 'Today' on shot 64, which leaves with shot 64's picture in the dissolve; shot 65, the credits card, carries no corner tag of its own"),
    ('es15', 'must_not_show', 5, "A corner tag that names a case other than the one the picture shows, or a shot with no corner tag",
     "A corner tag that names a case other than the one the picture shows, or a shot with no corner tag, the credits card of shot 65 alone excepted"),
]
CHANGED_ITEMS = {('es01', 'must_show'): [6], ('es02', 'must_show'): [0, 4], ('es09', 'must_show'): [1], ('es09', 'must_not_show'): [3],
                 ('es14', 'must_show'): [1, 5], ('es15', 'must_show'): [3], ('es15', 'must_not_show'): [5]}
CHANGED_SCENES = ('es01', 'es02', 'es09', 'es14', 'es15')
READ = P / 'contract-v5-read-20261222.md'
PLAN11 = FLAG / 'direction-manifest-v4-amendment-11-20261222.md'
AGENCIES = ['NASA', 'NOAA', 'USGS', 'Geological Survey', 'Naval Observatory', 'USNO', 'IERS', 'NIST']


def one_line(text):
    return ' '.join(text.split())


def unbind(s):
    for a, b in BINDING:
        s = s.replace(a, b)
    return s


class ContractV5(unittest.TestCase):
    def setUp(self):
        self.v4 = json.loads((P / 'contract-v4.json').read_bytes())
        self.v5 = json.loads(V5.read_bytes())

    def req(self, rid, doc=None):
        return [r for r in (doc or self.v5)['requirements'] if r['id'] == rid][0]

    def scene(self, sid, doc=None):
        return [s for s in (doc or self.v5)['scenes'] if s['scene'] == sid][0]

    def test_a_v4_file_unchanged_by_a_run(self):
        self.assertEqual(hashlib.sha256((P / 'contract-v4.json').read_bytes()).hexdigest(), V4_SHA)
        with tempfile.TemporaryDirectory() as d:
            r = subprocess.run([sys.executable, '-B', str(P / 'make_contract_v5.py'), '--at', '2026-12-22T00:00:00Z', '--write',
                                '--out', str(Path(d) / 'x.json')], cwd=REPO, capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(hashlib.sha256((P / 'contract-v4.json').read_bytes()).hexdigest(), V4_SHA)
        self.assertEqual(self.v4['frozen']['sha256'], V4_FROZEN)

    def test_top_level_keys(self):
        diff = {k for k in set(self.v4) | set(self.v5) if self.v4.get(k) != self.v5.get(k)}
        self.assertEqual(diff, {'version', 'audience', 'supersedes', 'notes', 'frozen', 'requirements', 'scenes'})
        self.assertEqual((self.v5['version'], self.v5['supersedes']['version']), (5, 4))
        self.assertEqual(self.v5['supersedes']['sha256'], V4_FROZEN)
        self.assertEqual(self.v5['notes'][:-1], self.v4['notes'])
        self.assertEqual({k for k in self.v4['audience'] if self.v4['audience'][k] != self.v5['audience'][k]}, {'source'})

    def test_b_scorecard_gates_budget_and_rejection_criteria_are_v4s(self):
        for key in ('scorecard', 'gates', 'budget', 'rejection_criteria', 'production_prompt', 'promise', 'journey', 'title',
                    'schema', 'section', 'section_profiles'):
            self.assertEqual(self.v4[key], self.v5[key], key)
        self.assertEqual((self.v5['scorecard']['threshold'], self.v5['scorecard']['dimension_floor_pct']), (90, 80))
        self.assertEqual([d['weight'] for d in self.v5['scorecard']['dimensions']], [25, 20, 20, 15, 10, 10])
        self.assertEqual(len(self.v5['gates']), 14)

    def test_c_no_row_added_removed_or_moved_and_only_the_script_binding_differs(self):
        self.assertEqual([r['id'] for r in self.v4['requirements']], [r['id'] for r in self.v5['requirements']])
        for o in self.v4['requirements']:
            n = self.req(o['id'])
            fields = {f for f in set(o) | set(n) if o.get(f) != n.get(f)}
            self.assertEqual(fields, CHANGED_REQ.get(o['id'], set()), o['id'])
            for f in fields:                                  # outside the script binding the text is v4's, character for character
                self.assertEqual(unbind(n[f]), o[f], (o['id'], f))
            for f in ('id', 'area', 'kind', 'mandatory'):
                self.assertEqual(o[f], n[f], (o['id'], f))
        self.assertEqual(unbind(self.v5['audience']['source']), self.v4['audience']['source'])

    def test_d_every_other_scene_is_equal_and_the_five_changed_scenes_change_where_said(self):
        os_ = {s['scene']: s for s in self.v4['scenes']}
        ns = {s['scene']: s for s in self.v5['scenes']}
        self.assertEqual(list(os_), list(ns))
        for sid in os_:
            self.assertEqual(os_[sid] == ns[sid], sid not in CHANGED_SCENES, sid)
        for sid in CHANGED_SCENES:
            self.assertEqual({k: v for k, v in os_[sid].items() if not k.startswith('must_')},
                             {k: v for k, v in ns[sid].items() if not k.startswith('must_')})
            for key in ('must_show', 'must_not_show'):
                self.assertEqual([i for i, (a, b) in enumerate(zip(os_[sid][key], ns[sid][key])) if a != b],
                                 CHANGED_ITEMS.get((sid, key), []), (sid, key))
                self.assertEqual(len(ns[sid][key]), len(os_[sid][key]) + ((sid, key) == ('es14', 'must_not_show')), (sid, key))
        self.assertEqual(ns['es14']['must_not_show'][:8], os_['es14']['must_not_show'])      # nothing forbidden is dropped
        self.assertEqual(len(ns['es14']['must_not_show']), 9)                                # one prohibition is added

    def test_d2_the_six_rows_of_section_an_have_the_readers_wording(self):
        read = one_line(READ.read_text(encoding='utf-8').replace('\n> ', ' '))
        for sid, key, i, old, new in APPROVED_AN:
            self.assertEqual(self.scene(sid, self.v4)[key][i], old)
            self.assertEqual(self.scene(sid)[key][i], new)
            self.assertIn(new.replace('no later than one second after', 'no later than half a second after'), read, (sid, key, i))
        note = self.v5['notes'][-1]
        amend = AMEND.read_text(encoding='utf-8')
        for words in (AN_QUESTION, 'Approve freeze v5'):
            self.assertIn('\n' + words + '\n', amend)
            self.assertIn("'" + words + "'", note)
        self.assertIn("It is not acceptance of the film, factual verification, rights clearance or permission to publish.", note)
        self.assertNotIn('await', json.dumps(self.v5))
        self.assertIn('rest on no sentence of sections X or AI', note)
        if 'frozen' not in self.v5:      # while a draft: the change record lists each, old and new text, with its authority
            record = one_line((P / 'contract-v5-change-record-20261222.md').read_text(encoding='utf-8'))
            for sid, key, i, old, new in APPROVED_AN:
                self.assertIn(old, record)
                self.assertIn(new, record)
            self.assertGreaterEqual(record.count('authority: owner section AN, 22 December 2026'), 6)
            self.assertIn(AN_QUESTION, record)
            self.assertNotIn("awaiting the owner's words", record)

    def test_d3_plan_amendment_11_is_the_one_named_and_lists_shot_60s_figures(self):
        raw = PLAN11.read_bytes()
        self.assertIn(hashlib.sha256(raw).hexdigest(), self.v5['notes'][-1])
        self.assertIn('docs/media-studio/flagship/earth-stops/' + PLAN11.name, self.v5['notes'][-1])
        text = raw.decode('utf-8')
        for line in ('| about 1.3 ms, 2015 (shot 60) | F-42, A2.21 |', '| 86,400 s (shot 60) | definition of the unit used by F-42 |',
                     "| 2020 to 2025, with bars to the values of A2.22 and the words 'slightly shorter' (shot 60) | F-44, A2.22 |",
                     '| axis from 0 to 3 ms (scale marks of the zoomed chart in shot 60) | F-42 |'):
            self.assertIn(line, text)
        self.assertIn(re.search(r"the working string is '(.+?)'; the exact string", self.scene('es14')['must_show'][1]).group(1), text)

    def test_d5_the_note_has_the_readers_sentence_on_the_script_and_its_hashes_are_the_files(self):
        found = re.findall(r'^> (The narration text of this version is script-v7\.7\.md.*)$', READ.read_text(encoding='utf-8'), re.M)
        self.assertEqual(len(found), 1)
        self.assertIn(found[0], self.v5['notes'][-1])
        self.assertEqual(re.findall(r'[0-9a-f]{64}', found[0]),
                         [hashlib.sha256((FLAG / n).read_bytes()).hexdigest() for n in ('script-v7.7.md', 'script-v7.7-status-20261222.md')])

    def test_d4_the_note_says_what_was_read_and_what_was_not(self):
        note = self.v5['notes'][-1]
        for clause in ('both SUPPORTED', 'FREEZE AFTER FIXES', 'had not been read independently when this note was written',
                       'did not open the source', 'the ten other scenes', 'R-A3 is not reworded', 'a paper count and not the master'):
            self.assertIn(clause, note, clause)
        for stale in ('has had no independent read', 'is still a proposal', 'still to be written', 'thirteen other scenes', 'Provisional'):
            self.assertNotIn(stale, note, stale)

    def test_e_owner_words_are_word_for_word_in_the_amendments_file(self):
        amend = one_line(AMEND.read_text(encoding='utf-8'))
        contract = json.dumps(self.v5, ensure_ascii=False)
        for q in OWNER_QUOTES:
            self.assertIn(q, amend, q)
            self.assertIn(json.dumps(q, ensure_ascii=False)[1:-1], contract, q)
        for sentence in (NEW_DAY + '.', NEW_FIELD + '.'):       # the sentences are section X's record of the chosen options
            self.assertIn(sentence, amend, sentence)
        self.assertIn("the sentences are the options' wording as section X records it", self.v5['notes'][-1])
        self.assertNotIn("owner's own sentence", contract)

    def test_f_the_review_file_is_the_one_named(self):
        self.assertEqual(hashlib.sha256(REVIEW.read_bytes()).hexdigest(), REVIEW_SHA)
        self.assertIn(REVIEW_SHA, self.v5['notes'][-1])
        review = REVIEW.read_text(encoding='utf-8')
        for fact in ('67.6439', '68.1024', '1.2562 ms', '**Factual verification: COMPLETE.**',
                     '**Factual verification: COMPLETE, on NASA rather than USGS.**'):
            self.assertIn(fact, review, fact)

    def test_1_v5_equals_the_makers_output_byte_for_byte(self):
        # A draft on disk must equal the maker's output byte for byte. A frozen file on disk is the maker's output plus a
        # `frozen` block: both are loaded as JSON, the file's `frozen` key is dropped, and the two must be deeply equal.
        raw = V5.read_bytes()
        at = self.v5['supersedes']['at']
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / 'contract-v5.json'
            r = subprocess.run([sys.executable, '-B', str(P / 'make_contract_v5.py'), '--at', at, '--write', '--out', str(out)],
                               cwd=REPO, capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)
            made = out.read_bytes()
        if 'frozen' in self.v5:
            self.assertEqual(json.loads(made), {k: v for k, v in self.v5.items() if k != 'frozen'})
        else:
            self.assertEqual(raw, made)

    def test_suite_passes_on_a_copy_with_a_frozen_block(self):
        if os.environ.get('V5_NO_NESTED'):
            self.skipTest('nested run')
        with tempfile.TemporaryDirectory() as d:
            copy = Path(d) / 'contract-v5.json'
            doc = json.loads(V5.read_bytes())
            doc['frozen'] = {'at': '2026-12-22T12:00:00Z', 'by': 'root', 'sha256': '0' * 64, 'relaxations': [], 'owner_quote': 'dummy'}
            copy.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
            env = dict(os.environ, V5_PATH=str(copy), V5_NO_NESTED='1', PYTHONDONTWRITEBYTECODE='1')
            r = subprocess.run([sys.executable, '-B', '-m', 'unittest', str(Path(__file__).resolve())], cwd=REPO, env=env,
                               capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr[-2000:])

    def test_2_the_old_required_content_is_gone_from_everything_that_binds(self):
        # the freeze block is history, not binding: its `relaxations` list quotes the superseded texts on purpose
        binding = json.dumps({k: v for k, v in self.v5.items() if k not in ('notes', 'supersedes', 'frozen')}, ensure_ascii=False)
        for gone in (OLD_FIELD, 'fast spin', 'molten iron and nickel', "one bar 'about 2 ms'",
                     "and the marks '2015' and 'since around 1820'", 'script v7.5', 'script-v7.5', 'check-script-v7.5', '1,359'):
            self.assertNotIn(gone, binding, gone)
        # where the old strings are still written, they are forbidden, not required
        es14 = self.scene('es14')
        self.assertNotIn('1820', ' '.join(es14['must_show']))
        self.assertNotIn('2 ms', ' '.join(es14['must_show']).replace('1.3 ms', ''))
        self.assertIn("('since around 1820')", es14['must_not_show'][8])

    def test_3_es09_line_and_the_order_of_the_picture(self):
        item = self.scene('es09')['must_show'][1]
        # the shot code reads the sentence out of this item with this expression (docs/media-studio/render/composite/moving.py)
        m = re.search(r"plain text line '(.+?)', not set as a quotation", item)
        self.assertEqual(m.group(1), NEW_FIELD)
        self.assertEqual(len([x for x in self.scene('es09')['must_show'] if "plain text line '" in x]), 1)
        old = self.scene('es09', self.v4)['must_show'][1]
        self.assertTrue(item.startswith(old.replace(OLD_FIELD, NEW_FIELD)))      # everything v4 asked for is still asked for
        for clause in ['in the order the narration says it', 'as cause and effect, not as labels laid over an unchanged picture',
                       '(1) first the flow', 'set apart from the inner core', 'with motion that can be seen inside it',
                       "(2) then the electric currents", "labelled 'electric currents'", 'appearing only after the flow is seen moving',
                       "(3) then the field", "named by the label 'magnetic field', appearing only after the currents",
                       'none comes in before the one it follows',
                       'the flow and the currents are still on screen when the field is named',
                       'by no field lines', 'shot 38 does not open on an empty or a still core']:
            self.assertIn(clause, item, clause)
        self.assertLess(item.index('(1) first the flow'), item.index('(2) then the electric currents'))
        self.assertLess(item.index('(2) then the electric currents'), item.index('(3) then the field'))

    def test_4_es09_keeps_every_prohibition(self):
        o, n = self.scene('es09', self.v4)['must_not_show'], self.scene('es09')['must_not_show']
        self.assertEqual(o[0], n[0])                                             # field lines stay forbidden
        self.assertEqual(n[0], 'Field lines, or any picture of the field fading or surviving on a stopped Earth')
        head = 'A claim that rotation alone creates the field ('
        self.assertTrue(o[3].startswith(head) and n[3].startswith(head))         # the prohibition is word for word; the bracket differs
        self.assertNotIn('molten', n[3])

    def test_5_es14_bar_source_line_and_no_timeline(self):
        item = self.scene('es14')['must_show'][1]
        for clause in ["axis 'excess over 86,400 s, milliseconds' from 0 to 3", 'one bar drawn to 1.3 on that axis',
                       "labelled 'about 1.3 ms'", "the note 'zoomed: only the excess is plotted, the whole day is 86,400 s'",
                       "the mark '2015'", 'a source line for the bar', "to the shot's last frame",
                       "'Source and credit' size of look-spec-v1.md section 4", 'readable at 480 x 270', 'never covered',
                       'the full reference is in the description', 'no later string may say less',
                       'under R-E5, which is unchanged, the line names no agency on screen',
                       'the average of the year 2015 alone', 'not joined to the per-century chart of shot 63 by an arrow, a sum or a shared axis',
                       "stands clear of the 2015 bar as its own labelled group (it may share the axis's zero line)",
                       "is drawn at the bar's own scale and so hangs below zero, uses only the values of ledger row F-44"]:
            self.assertIn(clause, item, clause)
        never = self.scene('es14')['must_not_show'][8]
        for clause in ["a bar labelled 'about 2 ms' or drawn to 2 on the axis", 'a timeline that starts at or marks the year 1820, a mark or any text for the year 1820', "'not exactly 86,400 s'"]:
            self.assertIn(clause, never, clause)

    def test_6_the_per_century_rate_stays_a_separate_measurement(self):
        o, n = self.scene('es14', self.v4), self.scene('es14')
        self.assertEqual(o['must_show'][4], n['must_show'][4])                   # the teal chart of shot 63
        self.assertIn("'1.78 ms per century, ancient eclipses to modern records, 720 BC to AD 2015'", n['must_show'][4])
        self.assertEqual(n['must_not_show'][1], 'The two chart colours swapped or the two charts presented as one measurement')
        self.assertNotIn('1.78', n['must_show'][1])

    def test_7_r_e5_is_not_widened_and_no_agency_is_put_on_screen(self):
        self.assertEqual(self.req('R-E5', self.v4), self.req('R-E5'))
        self.assertEqual(self.scene('es14', self.v4)['must_not_show'][7], self.scene('es14')['must_not_show'][7])
        working = re.search(r"the working string is '(.+?)'; the exact string", self.scene('es14')['must_show'][1]).group(1)
        for name in AGENCIES:
            self.assertNotIn(name, working, name)
        # nothing that binds names an agency the fact check did not read, and no new agency name enters a binding row
        old = json.dumps({k: v for k, v in self.v4.items() if k not in ('notes', 'supersedes', 'frozen')}, ensure_ascii=False)
        new = json.dumps({k: v for k, v in self.v5.items() if k not in ('notes', 'supersedes', 'frozen')}, ensure_ascii=False)
        for name in AGENCIES:
            self.assertEqual(old.count(name), new.count(name), name)
        note = self.v5['notes'][-1]
        self.assertIn('Pages of the US Geological Survey and of NOAA answered 403 and were not read', note)
        self.assertIn('no credit names them', note)

    def test_8_no_personal_name_is_added(self):
        added = self.v5['notes'][-1] + json.dumps(self.v5['supersedes']) + self.scene('es09')['must_show'][1] + \
            self.scene('es09')['must_not_show'][3] + self.scene('es14')['must_show'][1] + self.scene('es14')['must_not_show'][8] + \
            ' '.join(new for _, _, _, _, new in APPROVED_AN)
        # the only personal names version 4 carries are the two authors R-E6 credits; they are read from v4, not written here
        names = re.search(r'naming both authors \((\w+) and (\w+)\)', self.req('R-E6', self.v4)['text']).groups()
        self.assertEqual(len(names), 2)
        for name in names:
            self.assertNotIn(name, added, name)
        # and the changed rows cite people by no title either
        for word in (' Dr ', ' Dr. ', ' Prof', ' et al'):
            self.assertNotIn(word, added, word)

    def test_9_script_binding_against_the_script_on_disk(self):
        # This test fails by design when the script's tags move: the R-A5 row list in make_contract_v5.py (A5_ROWS_NEW) is then corrected before the freeze.
        script = FLAG / 'script-v7.7.md'
        if not script.is_file():
            self.skipTest('script-v7.7.md is not on disk')
        text = script.read_text(encoding='utf-8')
        self.assertIn(NEW_DAY + '.', text)
        self.assertIn(NEW_FIELD + '.', text)
        body = text[text.index('### The weather'):text.index('### The sea and the Moon')]
        cited = set()
        for tag in re.findall(r'\[([^\]]+)\]\s*$', body, flags=re.M):
            cited |= {t.strip() for t in tag.split(',') if re.fullmatch(r'[FP]-[0-9.]+', t.strip())}
        listed = re.search(r"\(they cite ([^)]+)\)", self.req('R-A5')['threshold']).group(1)
        self.assertEqual(cited, {t.strip() for t in listed.split(',')},
                         'R-A5 must list exactly the rows the two passages cite in script v7.7')

    def test_10_the_recorded_count_against_the_checker(self):
        checker = FLAG / 'check-script-v7.7.py'
        if not checker.is_file():
            self.skipTest('check-script-v7.7.py does not exist yet: the count and the checker named in R-CLASSES are provisional')
        r = subprocess.run([sys.executable, '-I', '-B', str(checker)], cwd=FLAG, capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout[-1500:])
        self.assertIn('spoken words: 1362', r.stdout)
        self.assertIn('1,362 spoken words, 77 tagged sentences, 53 factual (S 16, D 23, P 12, M 2), 21 meta, 3 unknown',
                      self.req('R-CLASSES')['threshold'])

    def test_11_the_checker_of_contracts_finds_the_draft_valid(self):
        sys.path.insert(0, str(REPO / 'skills/earnalism-audiovisual/software'))
        from eav import prove
        doc = {k: v for k, v in self.v5.items() if k != 'frozen'}
        self.assertEqual(prove.validate_contract(doc), [])
        self.assertEqual(prove.freeze_holds(doc), [])
        self.assertEqual(prove.method_problems(self.v4, doc), [])
        named = prove.validate_supersession(self.v4, doc)
        # the checker names every change to a frozen standard, stricter or not: exactly these ten, and no scorecard, gate,
        # budget or rejection-criterion line among them
        self.assertEqual([x.split(' changed')[0] for x in named],
                         ['mandatory requirement R-CLASSES', 'mandatory requirement R-A1', 'mandatory requirement R-A2',
                          'mandatory requirement R-A5', 'mandatory requirement R-C4', 'scene es01', 'scene es02', 'scene es09', 'scene es14', 'scene es15'])


if __name__ == '__main__':
    unittest.main()
