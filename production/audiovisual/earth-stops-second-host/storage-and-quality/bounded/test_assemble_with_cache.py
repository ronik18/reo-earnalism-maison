from hashlib import sha256
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import json
import sys
from tempfile import TemporaryDirectory
import unittest
from bounded_cache import CacheError, MIB
from assemble_with_cache import encode_plan
from test_bounded_cache import Reader


class AssemblyTests(unittest.TestCase):
    def setUp(self):
        scoped = TemporaryDirectory()
        self.addCleanup(scoped.cleanup)
        self.root = Path(scoped.name)
        self.reader = Reader()
        self.sources = [self.reader.add([b"a",b"b"]), self.reader.add([b"cd"])]
        self.plan = self.root/"plan.json"
        self.out = self.root/"out.mp4"
        self.doc = {"shots":[{"state":"READY","source":{"form":"video","review":"ACCEPTED","sha256":s.sha256}}
                             for s in self.sources]}
        self.approvals = 0
        mock_space = patch('bounded_cache.shutil.disk_usage', return_value=SimpleNamespace(free=20 * 1024**3))
        mock_space.start()
        self.addCleanup(mock_space.stop)

    def validate(self, doc):
        self.approvals += 1
        self.assertEqual(doc,self.doc)

    def execute(self, *, validate=None, decoder=None, plan_hash=None, checks=None, prefetch=True):
        self.plan.write_text(json.dumps(self.doc))
        return encode_plan(
            plan_path=self.plan, plan_hash=plan_hash or sha256(self.plan.read_bytes()).hexdigest(),
            sources=self.sources, backend=self.reader, validate_approval=validate or self.validate,
            encoder=lambda part:[sys.executable,"-c","import sys;open(sys.argv[1], 'xb').write(sys.stdin.buffer.read())",str(part)],
            decoder=decoder or (lambda row,path,sink:sink.write(path.read_bytes())),
            verify_encoded=checks or (lambda part,doc:{"test_bytes":part.stat().st_size}),
            output=self.out, lease=self.root/"lease", output_reserve=MIB, temporary_reserve=MIB, prefetch=prefetch,
        )

    def test_unaccepted_rejected_before_provider(self):
        self.doc["shots"][0]["source"]["review"]="VALIDATION_PENDING"
        with self.assertRaisesRegex(CacheError,"Frozen plan"):
            self.execute()
        self.assertFalse(self.out.exists())
        self.assertEqual(self.reader.opened,[])

    def test_exact_plan_required_before_provider(self):
        with self.assertRaisesRegex(CacheError,"hash mismatch"):
            self.execute(plan_hash="0"*64)
        self.assertEqual(self.reader.opened,[])

    def test_output_verified_before_commit(self):
        result=self.execute()
        self.assertEqual(self.out.read_bytes(),b"abcd")
        self.assertEqual(result["output_sha256"],sha256(b"abcd").hexdigest())
        self.assertEqual(self.approvals,2)
        self.assertNotEqual(result["verified_objects"],0)
        self.assertFalse(list(self.root.glob("eav-assembly-cache-*")))

    def test_single_clip_mode_preserves_output_and_both_approval_checks(self):
        def decode(row, path, sink):
            self.assertEqual(len(list(path.parent.glob("*.mov"))), 1)
            sink.write(path.read_bytes())

        result = self.execute(prefetch=False, decoder=decode)
        self.assertEqual(result["output_sha256"], sha256(b"abcd").hexdigest())
        self.assertEqual(self.approvals, 2)
        self.assertEqual(self.out.read_bytes(), b"abcd")

    def test_declined_second_gate_leaves_no_candidate(self):
        def validate(doc):
            self.validate(doc)
            if self.approvals==2:raise CacheError("Review drift")
        with self.assertRaisesRegex(CacheError,"Review drift"):
            self.execute(validate=validate)
        self.assertFalse(self.out.exists())

    def test_decoder_interruption_leaves_no_candidate(self):
        def decoder(row,path,sink):
            sink.write(path.read_bytes())
            raise CacheError("Decode interrupted")
        with self.assertRaisesRegex(CacheError,"Decode interrupted"):
            self.execute(decoder=decoder)
        self.assertFalse(self.out.exists())


if __name__=="__main__":
    unittest.main()
