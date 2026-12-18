"""Tests of the v4 draft maker (no test of make_contract_v3 exists, so this sits next to the maker).
   python3 -B -m pytest -p no:cacheprovider production/audiovisual/earth-stops/prove/test_contract_v4.py"""
import hashlib, json, subprocess, sys, unittest
from pathlib import Path
REPO = Path(__file__).resolve().parents[4]
P = REPO / 'production/audiovisual/earth-stops/prove'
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
    'the "stars invented" credit is dropped for this shot',
    "Resolve R04 through an independently verified, scientifically accurate and commercially cleared cloud-detail solution."]
CHANGED_REQ = {'R-ref-R04', 'R-E5'}


class ContractV4(unittest.TestCase):
    def setUp(self):
        self.v3 = json.loads((P / 'contract-v3.json').read_bytes())
        self.v4 = json.loads((P / 'contract-v4.json').read_bytes())

    def test_a_v3_file_unchanged_by_a_run(self):
        self.assertEqual(hashlib.sha256((P / 'contract-v3.json').read_bytes()).hexdigest(), V3_SHA)
        r = subprocess.run([sys.executable, '-B', str(P / 'make_contract_v4.py'), '--at', '2026-12-18T00:00:00Z'], cwd=REPO,
                           capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(hashlib.sha256((P / 'contract-v3.json').read_bytes()).hexdigest(), V3_SHA)

    def test_top_level_keys(self):
        diff = {k for k in set(self.v3) | set(self.v4) if self.v3.get(k) != self.v4.get(k)}
        self.assertEqual(diff, {'version', 'production_prompt', 'supersedes', 'notes', 'frozen', 'requirements', 'scenes'})
        self.assertNotIn('frozen', self.v4)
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

    def test_the_clause_appears_once(self):
        self.assertEqual(self.v3['production_prompt'].count(OLD), 1)
        p = self.v4['production_prompt']
        self.assertEqual(p.count(OLD + ", and shot 34, which shows a captioned NASA composite of satellite observations of today's Earth"), 1)
        self.assertEqual(p.count('shot 34'), 1)


if __name__ == '__main__':
    unittest.main()
