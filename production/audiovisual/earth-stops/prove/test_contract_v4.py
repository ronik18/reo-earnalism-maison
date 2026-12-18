"""Tests of the v4 draft maker (no test of make_contract_v3 exists, so this sits next to the maker).
   python3 -B -m unittest production/audiovisual/earth-stops/prove/test_contract_v4.py (from the repository root)"""
import hashlib, json, subprocess, sys, unittest
from pathlib import Path
REPO = Path(__file__).resolve().parents[4]
P = REPO / 'production/audiovisual/earth-stops/prove'
OLD = "except shot 24, which shows a captioned NASA photograph of today's Earth with the stopped-Earth material in a schematic inset"


class ContractV4(unittest.TestCase):
    def setUp(self):
        self.v3 = json.loads((P / 'contract-v3.json').read_bytes())
        self.v4 = json.loads((P / 'contract-v4.json').read_bytes())

    def test_v3_file_unchanged_by_a_run(self):
        before = hashlib.sha256((P / 'contract-v3.json').read_bytes()).hexdigest()
        r = subprocess.run([sys.executable, '-B', str(P / 'make_contract_v4.py'), '--at', '2026-12-18T00:00:00Z'], cwd=REPO,
                           capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(before, hashlib.sha256((P / 'contract-v3.json').read_bytes()).hexdigest())

    def test_only_allowed_keys_differ(self):
        diff = {k for k in set(self.v3) | set(self.v4) if self.v3.get(k) != self.v4.get(k)}
        self.assertEqual(diff, {'version', 'production_prompt', 'supersedes', 'notes', 'frozen'})
        self.assertNotIn('frozen', self.v4)
        self.assertEqual(self.v4['version'], 4)
        self.assertEqual(self.v4['supersedes']['version'], 3)
        self.assertEqual(self.v4['supersedes']['sha256'], self.v3['frozen']['sha256'])
        self.assertEqual(self.v4['notes'][:-1], self.v3['notes'])

    def test_r_ref_r04_row_is_byte_equal(self):
        row = lambda d: json.dumps([r for r in d['requirements'] if r['id'] == 'R-ref-R04'][0], sort_keys=True).encode()
        self.assertEqual(row(self.v3), row(self.v4))

    def test_the_clause_appears_once(self):
        self.assertEqual(self.v3['production_prompt'].count(OLD), 1)
        p = self.v4['production_prompt']
        self.assertEqual(p.count(OLD + ", and shot 34, which shows a captioned NASA composite of satellite data of today's Earth"), 1)
        self.assertEqual(p.count('shot 34'), 1)


if __name__ == '__main__':
    unittest.main()
