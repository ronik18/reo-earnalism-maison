"""Actual contract-input mutation checks; no provider or media processing."""
import importlib.util
from hashlib import sha256
import json
from pathlib import Path
import shutil
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('title_contract_inputs', HERE / 'validate_contract_inputs.py')
checker = importlib.util.module_from_spec(spec)
spec.loader.exec_module(checker)
TITLE = HERE.parent


class InputPins(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        (self.root / 'prove').mkdir()
        for name in ['source.json', 'plan.json', 'prove/contract-v1.json']:
            shutil.copy2(TITLE / name, self.root / name)

    def change(self, name, action):
        path = self.root / name
        data = json.loads(path.read_text())
        action(data)
        path.write_text(json.dumps(data))

    def test_actual_draft_has_exact_pins_and_all_source_fragments(self):
        self.assertEqual(checker.check(self.root), [])

    def test_changed_plan_is_refused_without_changing_contract(self):
        self.change('plan.json', lambda d: d['plan']['films'][0]['scenes'][0].update(seconds=999))
        self.assertIn('Missing or changed pin: plan.json', checker.check(self.root))

    def test_changed_source_bytes_are_refused(self):
        self.change('source.json', lambda d: d.update(language='other'))
        self.assertIn('Missing or changed pin: source.json', checker.check(self.root))

    def test_changed_content_hash_is_refused(self):
        self.change('source.json', lambda d: d.update(content_sha256='0' * 64))
        self.assertIn('Missing or changed pin: source.content_sha256', checker.check(self.root))

    def test_duplicate_input_pin_is_refused(self):
        self.change('prove/contract-v1.json', lambda d: d['notes'].append(next(n for n in d['notes'] if n.startswith('PIN '))))
        self.assertIn('Unrecognized or duplicate input pin', checker.check(self.root))

    def test_missing_scene_source_reference_is_refused(self):
        self.change('prove/contract-v1.json', lambda d: d['scenes'][0].update(must_show=['A generic garden']))
        self.assertIn('Scene paragraph references differ: f01s001', checker.check(self.root))

    def test_even_repinning_a_plan_does_not_hide_lost_source_words(self):
        self.change('plan.json', lambda d: d['plan']['films'][0]['scenes'][0]['blocks'][0].update(text='EVERY afternoon,'))
        digest = sha256((self.root / 'plan.json').read_bytes()).hexdigest()
        self.change('prove/contract-v1.json', lambda d: d.update(notes=[('PIN plan.json SHA256 ' + digest) if n.startswith('PIN plan.json ') else n for n in d['notes']]))
        self.assertTrue(any('Missing, repeated or reordered source fragment' in p for p in checker.check(self.root)))


if __name__ == '__main__':
    unittest.main()
