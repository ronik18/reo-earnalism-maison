from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import unittest
from bounded_cache import CacheError
from provenance_bundle import bind_records, require_remote_readback

class BundleTests(unittest.TestCase):
    def test_binding_and_missing_remote_record(self):
        with TemporaryDirectory() as tmp:
            d=Path(tmp)
            pin=sha256(b"x").hexdigest()
            (d/".media.json").write_text(json.dumps({"files":{"shot.mov":{"sha256":pin,"bytes":1,"key":f"media/sha256/{pin[:2]}/{pin}.mov"}}}))
            (d/"shot.manifest.json").write_text('{"maker": true}')
            (d/"shot.frame-records.json").write_text('{"frames": 1}')
            def validate(maker,frames,media):
                self.assertTrue(json.loads(maker.read_text())["maker"])
                self.assertEqual(json.loads(frames.read_text())["frames"],1)
                self.assertEqual(media,pin)
            args=dict(media_name="shot.mov",media_sha256=pin,media_size=1,storage_manifest=d/".media.json",
                      maker_manifest=d/"shot.manifest.json",frame_records=d/"shot.frame-records.json",validate_maker=validate)
            good=bind_records(**args)
            with self.assertRaises(CacheError):
                require_remote_readback(good,good["records"])
            self.assertTrue(require_remote_readback(good,good["records"]|{"media":good["media"]})["durable_provenance_verified"])
            args["media_sha256"]="1"*64
            with self.assertRaises(CacheError):
                bind_records(**args)
            args["frame_records"]=d/"missing.json"
            with self.assertRaises(CacheError):
                bind_records(**args)

if __name__=="__main__":
    unittest.main()
