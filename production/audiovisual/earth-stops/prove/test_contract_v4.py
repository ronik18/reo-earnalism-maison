"""Tests of the v4 draft maker (no test of make_contract_v3 exists, so this sits next to the maker).
   python3 -B -m pytest -p no:cacheprovider production/audiovisual/earth-stops/prove/test_contract_v4.py"""
import hashlib, json, os, shutil, subprocess, sys, tempfile, unittest
from pathlib import Path
REPO = Path(__file__).resolve().parents[4]
P = REPO / 'production/audiovisual/earth-stops/prove'
# The file under test: the real draft (or, after the freeze, the frozen file), or a copy named by V4_PATH. These tests never
# write the repository's contract-v4.json: the maker is always run with --out into a temporary folder.
V4 = Path(os.environ.get('V4_PATH') or P / 'contract-v4.json')
AMEND = REPO / 'docs/media-studio/OWNER_AMENDMENTS_20261218B.md'
OLD = "except shot 24, which shows a captioned NASA photograph of today's Earth with the stopped-Earth material in a schematic inset"
V3_SHA = '00278967d8baafce98f69786f28cc50ed6b25a1795b7b0bf15655d8fd80a22cb'
OWNER_QUOTES = [
    "Approved. Use NASA's 2012 satellite composite for shot 34 and assess R04 against its named visual attributes at the film's scientifically appropriate cinematic framing, subject to the following mandatory conditions:",
    "Preserve every existing R04 attribute, quality threshold and hard acceptance gate.",
    "Independently assess cloud patterns, planetary staging, cloud layering, morphology, optical depth and movement.",
    "Assess movement separately against the actual MV-3 moving footage. Never infer motion quality from a still image.",
    "Clearly identify the image as a composite of satellite observations from 4 January 2012, not a single photograph, live observation or visualization of the hypothetical stopped Earth.",
    "Verify original source provenance, applicable commercial-use rights, territorial eligibility and all required NASA/NOAA credits. Do not imply institutional endorsement.",
    "Preserve photographic and scientific integrity through documented cropping and resampling without misleading alterations.",
    "Treat any attribute that cannot be judged at the proposed framing as INSUFFICIENT EVIDENCE, never PASS.",
    "Independently review the finished shot, including compression, continuity and mobile-screen presentation.",
    "Record this authorization in the canonical owner amendments and versioned acceptance contract without modifying previously frozen contracts.",
    "Resolve R04 through an independently verified, scientifically accurate and commercially cleared cloud-detail solution."]
ROOT_OPTION_TEXT = 'the "stars invented" credit is dropped for this shot'  # root's words, approved by 'Approve both.'
CHANGED_REQ = {'R-ref-R04', 'R-E5'}


class ContractV4(unittest.TestCase):
    def setUp(self):
        self.v3 = json.loads((P / 'contract-v3.json').read_bytes())
        self.v4 = json.loads(V4.read_bytes())

    def test_a_v3_file_unchanged_by_a_run(self):
        self.assertEqual(hashlib.sha256((P / 'contract-v3.json').read_bytes()).hexdigest(), V3_SHA)
        with tempfile.TemporaryDirectory() as d:
            r = subprocess.run([sys.executable, '-B', str(P / 'make_contract_v4.py'), '--at', '2026-12-18T00:00:00Z', '--write',
                                '--out', str(Path(d) / 'x.json')], cwd=REPO, capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(hashlib.sha256((P / 'contract-v3.json').read_bytes()).hexdigest(), V3_SHA)

    def test_top_level_keys(self):
        diff = {k for k in set(self.v3) | set(self.v4) if self.v3.get(k) != self.v4.get(k)}
        self.assertEqual(diff, {'version', 'production_prompt', 'supersedes', 'notes', 'frozen', 'requirements', 'scenes'})
        self.assertEqual((self.v4['version'], self.v4['supersedes']['version']), (4, 3))
        self.assertEqual(self.v4['supersedes']['sha256'], self.v3['frozen']['sha256'])
        self.assertEqual(self.v4['notes'][:-1], self.v3['notes'])

    def test_b_every_other_row_and_scene_is_byte_equal(self):
        enc = lambda o: json.dumps(o, sort_keys=True, ensure_ascii=False).encode()
        o = {r['id']: r for r in self.v3['requirements']}
        n = {r['id']: r for r in self.v4['requirements']}
        self.assertEqual(set(n) - set(o), {'R-E8'})
        self.assertEqual(set(o) - set(n), set())
        for rid in o:
            self.assertEqual(enc(o[rid]) == enc(n[rid]), rid not in CHANGED_REQ, rid)
        os_ = {s['scene']: s for s in self.v3['scenes']}
        ns = {s['scene']: s for s in self.v4['scenes']}
        self.assertEqual(list(os_), list(ns))
        for sid in os_:
            self.assertEqual(enc(os_[sid]) == enc(ns[sid]), sid != 'es08', sid)
        self.assertEqual(os_['es08']['must_not_show'], ns['es08']['must_not_show'])
        self.assertEqual(len(os_['es08']['must_show']), len(ns['es08']['must_show']))
        self.assertNotIn("with 'stars invented' in the plate credit", ' '.join(ns['es08']['must_show']))

    def test_c_r04_text_and_threshold_equal_v3(self):
        o = [r for r in self.v3['requirements'] if r['id'] == 'R-ref-R04'][0]
        n = [r for r in self.v4['requirements'] if r['id'] == 'R-ref-R04'][0]
        self.assertEqual((o['text'], o['threshold']), (n['text'], n['threshold']))
        self.assertEqual(n['comparison'], 'attributes')
        self.assertEqual([a['name'] for a in n['attributes']], ['global cloud patterns', 'planetary staging', 'separate layers',
                         'consistent cloud morphology', 'restrained optical depth', 'movement'])
        self.assertTrue(all(a['mandatory'] for a in n['attributes']))
        self.assertTrue([a for a in n['attributes'] if a['name'] == 'movement'][0]['needs_motion'])
        self.assertIn('MV-3', n['framing'])
        self.assertIn('never from a still', n['framing'])

    def test_d_r_e8_exists_and_is_a_hard_gate(self):
        e8 = [r for r in self.v4['requirements'] if r['id'] == 'R-E8'][0]
        e7 = [r for r in self.v4['requirements'] if r['id'] == 'R-E7'][0]
        self.assertTrue(e8['mandatory'])
        self.assertEqual((e8['area'], e8['kind']), (e7['area'], e7['kind']))
        self.assertTrue(e8['threshold'] and e8['procedure'])

    def test_e_owner_quotes_are_word_for_word_in_the_amendments_file(self):
        amend = AMEND.read_text(encoding='utf-8')
        contract = json.dumps(self.v4, ensure_ascii=False)
        # the contract stores strings JSON-escaped; compare against the escaped form of each quote as it appears there
        for q in OWNER_QUOTES:
            self.assertIn(q, amend, q)
            self.assertIn(json.dumps(q, ensure_ascii=False)[1:-1], contract, q)

    def req(self, rid):
        return [r for r in self.v4['requirements'] if r['id'] == rid][0]

    def test_1_v4_equals_the_makers_output_byte_for_byte(self):
        # The maker builds into a temporary file. A draft on disk must equal it byte for byte. A frozen file on disk is
        # the maker's output plus a `frozen` block: both are loaded as JSON, the file's `frozen` key is dropped, and the
        # two documents must be deeply equal (the frozen block is the one thing the freeze adds).
        raw = V4.read_bytes()
        at = self.v4['supersedes']['at']
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / 'contract-v4.json'
            r = subprocess.run([sys.executable, '-B', str(P / 'make_contract_v4.py'), '--at', at, '--write', '--out', str(out)],
                               cwd=REPO, capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)
            made = out.read_bytes()
        if 'frozen' in self.v4:
            on_disk = {k: v for k, v in self.v4.items() if k != 'frozen'}
            self.assertEqual(json.loads(made), on_disk)
        else:
            self.assertEqual(raw, made)

    def test_suite_passes_on_a_copy_with_a_frozen_block(self):
        if os.environ.get('V4_NO_NESTED'):
            self.skipTest('nested run')
        with tempfile.TemporaryDirectory() as d:
            copy = Path(d) / 'contract-v4.json'
            doc = json.loads(V4.read_bytes())
            doc['frozen'] = {'at': '2026-12-18T12:00:00Z', 'by': 'root', 'sha256': '0' * 64, 'relaxations': [], 'owner_quote': 'dummy'}
            copy.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
            env = dict(os.environ, V4_PATH=str(copy), V4_NO_NESTED='1', PYTHONDONTWRITEBYTECODE='1')
            r = subprocess.run([sys.executable, '-B', '-m', 'unittest', str(Path(__file__).resolve())], cwd=REPO, env=env,
                               capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr[-2000:])

    def test_2_r_e8_carries_every_mandatory_clause(self):
        e8 = self.req('R-E8')
        t = e8['text'] + ' ' + e8['threshold']
        for clause in ['on screen on every frame of the shot', '390 px wide', 'composite of satellite observations of 4 January 2012',
                       "today's rotating Earth", 'single photograph, a live observation or the hypothetical stopped Earth',
                       'crop and resampling', 'pixel for pixel', 'any grade', 'recorded with prove-defect',
                       'D1, D2, D4 and D5', 'cuts 33 to 34 and 34 to 35', 'a break or a defect found',
                       'every published use of the image', 'thumbnails, shorts and social cuts',
                       "sits in a marked inset in the black space beyond the limb glow, clear of the planet's disc and glow on every frame",
                       "every credit that NASA's and NOAA's published conditions require",
                       'the description and the end card carry', 'wording of endorsement',
                       'zero open high defects of these kinds (as R-D5)',
                       "an independent reviewer watches the finished shot with its sound, at full size and at 390 px wide, and records "
                       "whether a first-time viewer could take the picture for a single photograph, a live observation or a view of a "
                       "stopped Earth, and a 'yes' fails the row",
                       'a2d98cb05cb99433027d24290ef4742aeff58ebb1b7b51ec3c51bdb581cdedd2']:
            self.assertIn(clause, t, clause)

    def test_3_r04_procedure_and_framing(self):
        r = self.req('R-ref-R04')
        sys.path.insert(0, str(REPO / 'skills/earnalism-audiovisual/software'))
        from eav import sections
        self.assertEqual(r['procedure'], sections.REFERENCE_PROCEDURE_ATTRIBUTES)
        f = r['framing']
        for clause in ['only on the actual MV-3 moving footage', 'never from a still', 'the lowest any of them receives',
                       'EACH of', 'delivery resolution and frame rate', 'judged again', 'INSUFFICIENT EVIDENCE, never a pass',
                       'finished shots 37, 59, 61 and 64', 'names the MV-3 files', 'does not pass']:
            self.assertIn(clause, f, clause)
        self.assertNotIn('best shot', f)

    def test_4_r_e5_exception_is_exactly_the_two_captions(self):
        o = [r for r in self.v3['requirements'] if r['id'] == 'R-E5'][0]['text']
        n = self.req('R-E5')['text']
        a = "and the caption of shot 24 that R-E7 requires,"
        b = "and the captions of shots 24 and 34 that R-E7 and R-E8 require,"
        self.assertEqual(o.count(a), 1)
        self.assertEqual(n, o.replace(a, b))

    def test_5_es08_and_r_e8_do_not_contradict(self):
        es08 = [s for s in self.v4['scenes'] if s['scene'] == 'es08'][0]
        item = es08['must_show'][1]
        self.assertNotIn("over today's clouds", item)
        self.assertIn("in an inset of the textbook cell beside today's clouds tagged 'Today', never over the planet", item)
        self.assertNotIn('does not lie over the picture', self.req('R-E8')['threshold'])
        self.assertIn('clear of the planet', self.req('R-E8')['threshold'])

    def test_6_owner_sentences_are_word_for_word_and_root_text_is_attributed_to_root(self):
        import re
        amend = AMEND.read_text(encoding='utf-8')
        text = json.dumps(self.v4, ensure_ascii=False)
        for q in OWNER_QUOTES:
            self.assertIn(q, amend, q)
        # every single-quoted sentence the contract attributes to the owner in R04 authority, R-E8 text is in the file
        for field in (self.req('R-ref-R04')['authority'], self.req('R-E8')['text']):
            for q in re.findall(r"'((?:Approved|Preserve|Independently|Assess|Clearly|Verify|Treat|Record)[^']*?[.:])'", field):
                self.assertIn(q, amend, q)
        # root's option text is in section M's root note and is labelled as root's wherever the contract quotes it
        self.assertIn(ROOT_OPTION_TEXT, amend)
        for where in (self.req('R-ref-R04')['authority'], [s for s in self.v4['scenes'] if s['scene'] == 'es08'][0]['must_show'][1]):
            self.assertIn("root's option text", where)
        self.assertNotIn("owner's own sentence", text)

    def test_the_clause_appears_once(self):
        self.assertEqual(self.v3['production_prompt'].count(OLD), 1)
        p = self.v4['production_prompt']
        self.assertEqual(p.count(OLD + ", and shot 34, which shows a captioned NASA composite of satellite observations of today's Earth"), 1)
        self.assertEqual(p.count('shot 34'), 1)


if __name__ == '__main__':
    unittest.main()
