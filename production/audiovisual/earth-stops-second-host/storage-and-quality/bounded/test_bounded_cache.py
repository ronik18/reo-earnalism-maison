import hashlib
from io import BytesIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from bounded_cache import (
    AssemblyCache, CacheError, MIN_FLOOR, MIB, cache_workspace, decode_manifest, forecast, host_lease,
)

def pin(data):
    return hashlib.sha256(data).hexdigest()

class Reader:
    def __init__(self):
        self.blobs = {}
        self.opened = []
        self.bad_meta = None
        self.corrupt = None

    def add(self, chunks):
        joined = b"".join(chunks)
        digest = pin(joined)
        entry = {"bytes": len(joined), "sha256": digest, "key": f"media/sha256/{digest[:2]}/{digest}.mov"}
        if len(chunks) > 1:
            entry["parts"] = [{"sha256": pin(data), "bytes": len(data)} for data in chunks]
        source = decode_manifest("shot.mov", entry)
        self.blobs.update({part.key: data for part, data in zip(source.parts, chunks)})
        return source

    def stat(self, key):
        return len(self.blobs[key]), "InfrequentAccess" if self.bad_meta == key else "Standard"

    def open(self, key):
        self.opened.append(key)
        value = self.blobs[key]
        return BytesIO((b"!" + value[1:]) if self.corrupt == key else value)

class CacheTests(unittest.TestCase):
    def setUp(self):
        self.scope = TemporaryDirectory()
        self.addCleanup(self.scope.cleanup)
        self.root = Path(self.scope.name)
        self.reader = Reader()
        self.sources = [self.reader.add([b"ab", b"cde"]), self.reader.add([b"fg"]), self.reader.add([b"hijk"])]
        self.cap = forecast(self.sources, output=MIB, temporary=MIB)
        self.free = self.cap.minimum_free + MIB
        self.out = 0

    def execute(self, callback, *, prefetch=True):
        with cache_workspace(self.root, self.root/"lease", [s.sha256 for s in self.sources]) as d:
            self.assertEqual(json.loads((d/"selection.json").read_text()), [s.sha256 for s in self.sources])
            cache = AssemblyCache(d, self.sources, self.reader, self.cap,
                                  free_bytes=lambda:self.free, used_output=lambda:self.out)
            return cache.consume(callback, prefetch=prefetch)

    def test_multipart_order_and_cleanup(self):
        decoded = []
        untouched = self.root / "source.mov"
        untouched.write_bytes(b"original")
        self.assertEqual(self.execute(lambda i,p: decoded.append((i,p.read_bytes()))), 4)
        self.assertEqual(decoded, [(0,b"abcde"),(1,b"fg"),(2,b"hijk")])
        self.assertEqual(untouched.read_bytes(), b"original")
        self.assertEqual(set(x.name for x in self.root.iterdir()), {"lease","source.mov"})

    def test_single_clip_forecast_and_no_neighbour_fetch_during_decode(self):
        pair = self.cap.cache
        self.cap = forecast(self.sources, output=MIB, temporary=MIB, prefetch=False)
        self.assertEqual(self.cap.cache, max(source.size for source in self.sources))
        self.assertLess(self.cap.cache, pair)
        self.free = self.cap.minimum_free
        decoded = []

        def decode(index, path):
            self.assertEqual(len(list(path.parent.glob("*.mov"))), 1)
            expected = [part.key for source in self.sources[:index + 1] for part in source.parts]
            self.assertEqual(self.reader.opened, expected)
            decoded.append(path.read_bytes())

        with self.assertRaisesRegex(CacheError, "window"):
            self.execute(decode)
        self.assertEqual(self.reader.opened, [])
        self.assertEqual(self.execute(decode, prefetch=False), 4)
        self.assertEqual(decoded, [b"abcde", b"fg", b"hijk"])

    def test_preflight_rejects_nonstandard_before_get(self):
        self.reader.bad_meta = self.sources[2].parts[0].key
        with self.assertRaisesRegex(CacheError, "Standard"):
            self.execute(lambda *a:self.fail("decode ran"))
        self.assertEqual(self.reader.opened,[])

    def test_corruption_prevents_decode_and_restart_reuses_pins(self):
        self.reader.corrupt = self.sources[0].parts[1].key
        with self.assertRaisesRegex(CacheError,"SHA-256"):
            self.execute(lambda *a:self.fail("decode ran"))
        self.assertEqual([p.name for p in self.root.iterdir()], ["lease"])
        self.reader.corrupt = None
        self.assertEqual(self.execute(lambda *a:None), 4)

    def test_low_disk_prevents_get(self):
        self.free=self.cap.minimum_free-1
        with self.assertRaisesRegex(CacheError,"Insufficient"):
            self.execute(lambda *a:self.fail("decode ran"))
        self.assertEqual(self.reader.opened,[])

    def test_output_guard_stops(self):
        def decode(*a):
            self.out = self.cap.output
        with self.assertRaisesRegex(CacheError,"reservation"):
            self.execute(decode)

    def test_second_writer_refused(self):
        with host_lease(self.root/"lease"):
            with self.assertRaisesRegex(CacheError,"lease"):
                self.execute(lambda *a:self.fail("decode ran"))

    def test_decoder_failure_does_not_reuse_partial_file(self):
        def decode(*a):
            raise RuntimeError("decoding failed")
        with self.assertRaisesRegex(RuntimeError, "decoding failed"):
            self.execute(decode)
        self.assertEqual([p.name for p in self.root.iterdir()], ["lease"])

    def test_bad_part_total_refused(self):
        real = self.sources[0]
        entry={"key":real.parts[0].key.split(".part-")[0],"sha256":real.sha256,"bytes":real.size,
               "parts":[{"bytes":1,"sha256":real.parts[0].sha256}]}
        with self.assertRaisesRegex(CacheError,"sizes"):
            decode_manifest("shot.mov",entry)

if __name__ == "__main__":
    unittest.main()
