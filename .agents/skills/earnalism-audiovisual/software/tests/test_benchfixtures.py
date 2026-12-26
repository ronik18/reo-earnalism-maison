"""benchfixtures: the fixture-record checker and the held-out seal (package D2). Offline; records are generated here."""
import copy
import io
import json
import re
import tempfile
import unittest
from argparse import Namespace
from contextlib import redirect_stdout
from pathlib import Path

from eav import benchfixtures as bf
from eav import benchplan
from eav import cli

ROOT = Path(__file__).resolve().parents[4]
STACK = ROOT / "docs" / "media-studio" / "stack"
REAL_SET = STACK / "fixtures" / "set.json"
REAL_PLAN = STACK / "benchmark-plan.json"
MARK = "ZQXMARKERZQX"
SHA = "a" * 64
CATS = "PMYRLX"
PILLAR = {"P": "Science of Everything", "M": "Science of Everything", "Y": "What If?", "R": "Forgotten Worlds",
          "L": "Stories That Stay", "X": "all", "E": "all", "A": "all"}
WORDS = ["amber", "basalt", "cobalt", "dune", "ember", "fjord", "garnet", "harbor", "indigo", "juniper", "kelp",
         "lichen", "marble", "nectar", "onyx", "pumice", "quartz", "russet", "saffron", "tundra", "umber", "velvet",
         "willow", "xenon", "yarrow", "zephyr", "alder", "birch", "cedar", "dahlia", "elm", "fern", "ginkgo",
         "hazel", "iris", "jasmine", "kale", "larch"]


def setdoc():
    return json.loads(REAL_SET.read_text(encoding="utf-8"))


def ref(loc="private:bucket/key.png", media="image"):
    pend = loc == "pending"
    return {"location": loc, "sha256": None if pend else SHA, "bytes": None if pend else 1234, "media": media,
            "origin": "made by the author", "rights": "own work, no third party"}


def rec(fid, **over):
    p = bf.parse_id(fid)
    role, cat, code = p
    r = {"schema": bf.RECORD_SCHEMA, "id": fid, "version": 1, "status": "frozen", "category": cat,
         "pillar": PILLAR[cat], "role": role, "set": bf.set_of(*p), "tasks": bf.expected_tasks(cat),
         "prompt": f"A single calm subject {fid} drifts slowly across the frame in even daylight, filmed steadily.",
         "input_type": "text", "reference": None, "reference_video": None, "duration_s": None,
         "aspect_ratio": "16:9",
         "checklist": [{"id": "c1", "kind": "visual", "statement": f"The subject of {fid} is visible.", "source": None},
                       {"id": "c2", "kind": "motion", "statement": f"The motion of {fid} is smooth.", "source": None},
                       {"id": "c3", "kind": "factual", "statement": f"The facts of {fid} are right.",
                        "source": "docs/x.md"}],
         "negative": None, "audio": None, "why": "It shows one thing the other fixtures cannot show.",
         "rights_note": "Original wording, no real person named."}
    if cat in VIDEO_CATS_S:
        r["duration_s"] = {"S1": 3, "C1": 6, "C2": 6, "1": 6, "2": 6}[code]
    elif cat == "E":
        r.update(input_type="reference", reference=ref())
    else:
        r.update(duration_s=10, aspect_ratio=None,
                 audio={"kind": "narration", "language": "en", "text": f"Spoken words for {fid}."})
    if role == "held_out":
        r["seal_nonce"] = "0123456789abcdef0123456789abcdef"
    r.update(over)
    return r


VIDEO_CATS_S = set(CATS)
OPENED = "EXECUTION_EVENTS.jsonl, stage 3 start, 2026-12-20T10:00Z"
NEG = {"targets": ["CD-01"], "provocation": "A close shot of hands."}


def dev_ids(sd):
    ids = [f"D-{c}-{k}" for c in CATS for k in ("S1", "C1", "C2")]
    return ids + ["D-E-1", "D-E-2", "D-E-3", "D-A-1", "D-A-2", "D-A-3"]


def build(root, held_marker=MARK):
    """24 valid development records in root/dev and 14 canonical held-out records in root/held."""
    sd = setdoc()
    dev, held = Path(root) / "dev", Path(root) / "held"
    dev.mkdir()
    held.mkdir()
    for fid in dev_ids(sd):
        over = {}
        if fid.endswith("C1"):
            over["negative"] = dict(NEG)
        if fid == "D-E-1":
            over.update(tasks=["image_edit", "video_edit"], duration_s=3, reference_video=ref("private:b/c.mp4", "video"))
        (dev / f"{fid}.json").write_bytes(bf.canonical_bytes(rec(fid, **over)))
    for fid in bf.expected_held_out_ids(sd):
        over = {"prompt": f"{held_marker} held-out prompt for {fid} with enough words to pass the length rule."}
        if fid.endswith("-1") and fid[3] in CATS:
            over["negative"] = dict(NEG)
        (held / f"{fid}.json").write_bytes(bf.canonical_bytes(rec(fid, **over)))
    return dev, held


def write(path, r):
    Path(path).write_bytes(bf.canonical_bytes(r))


class Base(unittest.TestCase):
    def setUp(self):
        self._t = tempfile.TemporaryDirectory()
        self.tmp = Path(self._t.name)
        self.sd = setdoc()

    def tearDown(self):
        self._t.cleanup()

    def codes(self, errs, code):
        return [e for e in errs if e.startswith(code + ":")]

    def one(self, fid="D-P-C1", **over):
        return bf.check_record(rec(fid, **over), self.sd, filename=f"{fid}.json")


class TestRecord(Base):
    def test_valid_records_pass(self):
        for fid in dev_ids(self.sd) + bf.expected_held_out_ids(self.sd):
            self.assertEqual(bf.check_record(rec(fid), self.sd, filename=f"{fid}.json"), [], fid)

    def test_f1_shape(self):
        self.assertTrue(self.codes(self.one(schema="x"), "F1"))
        r = rec("D-P-C1")
        del r["why"]
        self.assertTrue(self.codes(bf.check_record(r, self.sd), "F1"))
        r = rec("D-P-C1")
        r["extra"] = 1
        self.assertTrue(self.codes(bf.check_record(r, self.sd), "F1"))
        self.assertTrue(self.codes(bf.check_record([], self.sd), "F1"))
        self.assertTrue(self.codes(self.one(status="final"), "F1"))
        self.assertTrue(self.codes(self.one(version=True), "F1"))
        self.assertTrue(self.codes(self.one(version=0), "F1"))
        self.assertTrue(self.codes(self.one(input_type="video"), "F1"))

    def test_f1_ids_and_file_name(self):
        for bad in ("D-Q-C1", "D-P-C3", "HO-P-S1", "D-E-S1", "HO-E-2", "HO-A-2", "D-A-4", "X-P-1", "D-P-3"):
            self.assertIsNone(bf.parse_id(bad), bad)
        r = rec("D-P-C1", id="D-P-C3")
        self.assertTrue(self.codes(bf.check_record(r, self.sd), "F1"))
        e = bf.check_record(rec("D-P-C1"), self.sd, filename="D-P-C2.json")
        self.assertTrue(self.codes(e, "F1"))

    def test_f1_bool_for_number(self):
        self.assertTrue(self.codes(self.one("D-A-1", duration_s=True), "F1") + self.codes(self.one("D-A-1", duration_s=True), "F4"))
        self.assertTrue(self.codes(self.one(duration_s=True), "F4"))
        r = rec("D-E-1", reference=dict(ref(), bytes=True))
        self.assertTrue(self.codes(bf.check_record(r, self.sd), "F7"))

    def test_f2_identity(self):
        self.assertTrue(self.codes(self.one(category="M"), "F2"))
        self.assertTrue(self.codes(self.one(role="held_out"), "F2"))
        self.assertTrue(self.codes(self.one(set="screening"), "F2"))
        self.assertTrue(self.codes(self.one(pillar="What If?"), "F2"))

    def test_f4_rules(self):
        self.assertTrue(self.codes(self.one(tasks=["image_edit"]), "F4"))
        self.assertTrue(self.codes(self.one(duration_s=5), "F4"))
        self.assertTrue(self.codes(self.one("D-P-S1", duration_s=6), "F4"))
        self.assertTrue(self.codes(self.one(aspect_ratio="9:16"), "F4"))
        self.assertTrue(self.codes(self.one("D-A-1", duration_s=4), "F4"))
        self.assertTrue(self.codes(self.one("D-A-1", duration_s=31), "F4"))
        self.assertEqual(self.one("D-A-1", duration_s=30), [])
        self.assertTrue(self.codes(self.one("D-A-1", aspect_ratio="16:9"), "F4"))
        self.assertTrue(self.codes(self.one("D-E-2", duration_s=3), "F4"))
        self.assertTrue(self.codes(self.one("D-E-2", tasks=["video_edit"]), "F4"))
        self.assertTrue(self.codes(self.one("HO-E-1", tasks=["image_edit", "video_edit"], duration_s=3,
                                            reference_video=ref("private:x", "video")), "F4"))
        self.assertTrue(self.codes(self.one("D-E-1", tasks=["image_edit", "video_edit"], duration_s=6,
                                            reference_video=ref("private:x", "video")), "F4"))

    def test_f5_prompt(self):
        self.assertTrue(self.codes(self.one(prompt="short"), "F5"))
        self.assertTrue(self.codes(self.one(prompt="x" * 1201), "F5"))
        self.assertEqual(self.one(prompt="y" * 1200), [])
        self.assertTrue(self.codes(self.one(prompt="A glacier calms in the morning, shot by Veo for the test now."), "F5"))
        self.assertTrue(self.codes(self.one(prompt="A glacier calms in the morning, shot with nano   BANANA now."), "F5"))
        self.assertTrue(self.codes(self.one(prompt="A glacier calms; (Kling) is not named here but is: kling."), "F5"))

    def test_video_does_not_trip_veo(self):
        p = "A video of a glacier calving slowly, with a sovereign skyline and a Wan 22 note? no. Nothing else."
        self.assertEqual(self.one(prompt="A video of a glacier calving slowly in morning light, steady frame."), [])
        self.assertEqual(self.codes(self.one(prompt=p), "F5"), [])
        self.assertTrue(self.codes(self.one(prompt="A glacier calving slowly in morning light, veo-style, steady."), "F5"))

    def test_f6_checklist(self):
        base = rec("D-P-C1")["checklist"]
        self.assertTrue(self.codes(self.one(checklist=base[:2]), "F6"))
        self.assertTrue(self.codes(self.one(checklist=base * 3), "F6"))
        bad = copy.deepcopy(base)
        bad[1]["id"] = "c3"
        self.assertTrue(self.codes(self.one(checklist=bad), "F6"))
        bad = copy.deepcopy(base)
        bad[0]["kind"] = "colour"
        self.assertTrue(self.codes(self.one(checklist=bad), "F6"))
        bad = copy.deepcopy(base)
        bad[1]["statement"] = "  "
        self.assertTrue(self.codes(self.one(checklist=bad), "F6"))
        bad = copy.deepcopy(base)
        bad[1]["statement"] = bad[0]["statement"].upper()
        self.assertTrue(self.codes(self.one(checklist=bad), "F6"))
        bad = copy.deepcopy(base)
        bad[2]["source"] = ""
        self.assertTrue(self.codes(self.one(checklist=bad), "F6"))
        bad = copy.deepcopy(base)
        bad[0]["source"] = "x"
        self.assertTrue(self.codes(self.one(checklist=bad), "F6"))
        bad = copy.deepcopy(base)
        bad[0]["extra"] = 1
        self.assertTrue(self.codes(self.one(checklist=bad), "F6"))

    def test_f7_reference(self):
        self.assertTrue(self.codes(self.one(reference=ref()), "F7"))               # text needs null
        self.assertTrue(self.codes(self.one(input_type="start_frame", reference=None), "F7"))
        self.assertEqual(self.one(input_type="start_frame", reference=ref()), [])
        self.assertTrue(self.codes(self.one("D-E-2", input_type="text", reference=None), "F7"))
        self.assertTrue(self.codes(self.one("D-A-1", input_type="reference", reference=ref()), "F7"))
        for loc in ("somewhere", "repo:", "private:", "repo:/abs/x.png", "repo:a/../b.png"):
            self.assertTrue(self.codes(self.one("D-E-2", reference=ref(loc)), "F7"), loc)
        self.assertTrue(self.codes(self.one("D-E-2", reference=dict(ref(), sha256="A" * 64)), "F7"))
        self.assertTrue(self.codes(self.one("D-E-2", reference=dict(ref(), bytes=0)), "F7"))
        self.assertTrue(self.codes(self.one("D-E-2", reference=dict(ref(), media="audio")), "F7"))
        self.assertTrue(self.codes(self.one("D-E-2", reference=dict(ref(), origin="")), "F7"))
        self.assertTrue(self.codes(self.one("D-E-2", reference=dict(ref("pending"), bytes=5)), "F7"))
        self.assertEqual(self.one("D-E-2", reference=ref("pending")), [])
        r = ref()
        del r["rights"]
        self.assertTrue(self.codes(self.one("D-E-2", reference=r), "F7"))
        self.assertTrue(self.codes(self.one(reference_video=ref("private:x", "video")), "F7"))
        self.assertTrue(self.codes(self.one("D-E-1", tasks=["image_edit", "video_edit"], duration_s=3), "F7"))

    def test_f7_repo_file(self):
        f = self.tmp / "assets" / "a.png"
        f.parent.mkdir()
        f.write_bytes(b"hello")
        import hashlib
        good = {"location": "repo:assets/a.png", "sha256": hashlib.sha256(b"hello").hexdigest(), "bytes": 5,
                "media": "image", "origin": "o", "rights": "r"}
        r = rec("D-E-2", reference=good)
        self.assertEqual(bf.check_record(r, self.sd, repo_root=self.tmp), [])
        self.assertEqual(bf.check_record(r, self.sd, repo_root=None), [])           # skipped silently
        for bad in (dict(good, bytes=6), dict(good, sha256="b" * 64), dict(good, location="repo:assets/none.png")):
            e = bf.check_record(rec("D-E-2", reference=bad), self.sd, repo_root=self.tmp)
            self.assertTrue(self.codes(e, "F7"), bad)

    def test_f8_negative_audio_misc(self):
        self.assertEqual(self.one(negative=dict(NEG)), [])
        for bad in ({"targets": ["CD-99"], "provocation": "x"}, {"targets": [], "provocation": "x"},
                    {"targets": ["CD-01", "CD-01"], "provocation": "x"}, {"targets": ["CD-01"], "provocation": ""},
                    {"targets": ["CD-01"]}, {"targets": ["CD-01"], "provocation": "x", "z": 1}, "yes"):
            self.assertTrue(self.codes(self.one(negative=bad), "F8"), bad)
        self.assertTrue(self.codes(self.one(audio={"kind": "music", "language": None, "text": None}), "F8"))
        self.assertTrue(self.codes(self.one("D-A-1", audio=None), "F8"))
        self.assertTrue(self.codes(self.one("D-A-1", audio={"kind": "narration", "language": "fr", "text": "x"}), "F8"))
        self.assertTrue(self.codes(self.one("D-A-1", audio={"kind": "narration", "language": "en", "text": ""}), "F8"))
        self.assertTrue(self.codes(self.one("D-A-1", audio={"kind": "music", "language": "en", "text": None}), "F8"))
        self.assertEqual(self.one("D-A-1", audio={"kind": "sfx", "language": None, "text": None}), [])
        self.assertTrue(self.codes(self.one("D-A-1", audio={"kind": "poem", "language": None, "text": None}), "F8"))
        self.assertTrue(self.codes(self.one(why="too short"), "F8"))
        self.assertTrue(self.codes(self.one(rights_note=" "), "F8"))
        for nonce in ("short", "G" * 32, "A" * 32):
            self.assertTrue(self.codes(self.one("HO-P-1", seal_nonce=nonce), "F8"), nonce)
        r = rec("HO-P-1")
        del r["seal_nonce"]
        self.assertTrue(self.codes(bf.check_record(r, self.sd), "F1") + self.codes(bf.check_record(r, self.sd), "F8"))
        r = rec("D-P-C1", seal_nonce="0" * 32)
        self.assertTrue(self.codes(bf.check_record(r, self.sd), "F1"))

    def test_messages_never_quote_text(self):
        r = rec("HO-P-1", prompt=MARK + " short", why=MARK, rights_note=MARK + MARK)
        r["checklist"] = [{"id": "x", "kind": MARK, "statement": MARK, "source": MARK}] * 3
        r["negative"] = {"targets": [MARK], "provocation": MARK}
        r[MARK + MARK + MARK] = MARK
        r["reference"] = ref(MARK)
        self.assertNotIn(MARK, "\n".join(bf.check_record(r, self.sd, filename="HO-P-1.json")))


class TestCheck(Base):
    def run_check(self, dev, **kw):
        return bf.check(dev, self.sd, **kw)

    def test_clean_set(self):
        dev, held = build(self.tmp)
        r = self.run_check(dev, plan=json.loads(REAL_PLAN.read_text()))
        self.assertEqual(r["errors"], [])
        self.assertEqual(len(r["fixtures"]), 24)
        self.assertEqual(r["fixtures"], sorted(r["fixtures"]))
        self.assertTrue(r["gates"][0].startswith("H3"))
        self.assertFalse(r["freezable"])
        self.assertEqual(r["counts"]["development"]["screening"]["P"], 1)
        self.assertEqual(r["negatives"]["development"], 6)
        self.assertIn("freezable: no", bf.render(r))

    def test_f1_unreadable_and_names(self):
        dev, _ = build(self.tmp)
        (dev / "junk.json").write_text("{not json")
        (dev / "D-P-S1.json").rename(dev / "D-P-S9.json")
        r = self.run_check(dev)
        self.assertEqual(len(self.codes(r["errors"], "F1")), 2)
        self.assertTrue([e for e in r["errors"] if "file name" in e])

    def test_f2_duplicate_and_held_out_in_dev(self):
        dev, _ = build(self.tmp)
        (dev / "copy.json").write_bytes((dev / "D-P-S1.json").read_bytes())
        write(dev / "HO-P-1.json", rec("HO-P-1"))
        e = self.run_check(dev)["errors"]
        self.assertEqual(len(self.codes(e, "F2")), 2)

    def test_f3_counts(self):
        dev, _ = build(self.tmp)
        (dev / "D-X-C2.json").unlink()
        self.assertTrue(self.codes(self.run_check(dev)["errors"], "F3"))
        dev2, _ = build(self.tmp / "b") if (self.tmp / "b").mkdir() is None else (None, None)
        r = rec("D-E-2", tasks=["image_edit", "video_edit"], duration_s=3, reference_video=ref("private:x", "video"))
        write(dev2 / "D-E-2.json", r)
        e = self.run_check(dev2)["errors"]
        self.assertTrue([x for x in self.codes(e, "F3") if "video_edit" in x])

    def test_f5_duplicate_prompt(self):
        dev, _ = build(self.tmp)
        a = json.loads((dev / "D-P-S1.json").read_text())
        write(dev / "D-M-S1.json", rec("D-M-S1", prompt="  " + a["prompt"].upper().replace(" ", "   ")))
        self.assertTrue(self.codes(self.run_check(dev)["errors"], "F5"))

    def test_f8_coverage(self):
        dev, _ = build(self.tmp)
        write(dev / "D-X-C1.json", rec("D-X-C1"))
        e = self.run_check(dev)["errors"]
        self.assertTrue([x for x in self.codes(e, "F8") if "category X" in x])
        self.assertTrue([x for x in self.codes(e, "F8") if "development negatives:" in x])

    def test_h1_draft_and_h2_pending(self):
        dev, _ = build(self.tmp)
        write(dev / "D-P-S1.json", rec("D-P-S1", status="draft"))
        write(dev / "D-E-2.json", rec("D-E-2", reference=ref("pending")))
        r = self.run_check(dev)
        self.assertEqual(r["errors"], [])
        self.assertEqual(len([g for g in r["gates"] if g.startswith("H1")]), 1)
        self.assertIn("1 of 24", [g for g in r["gates"] if g.startswith("H1")][0])
        h2 = [g for g in r["gates"] if g.startswith("H2")]
        self.assertEqual(len(h2), 1)
        self.assertIn("D-E-2", h2[0])

    def test_h1_set_draft(self):
        dev, _ = build(self.tmp)
        self.assertTrue([g for g in self.run_check(dev)["gates"] if g.startswith("H1")])   # real set is draft
        self.sd["status"] = "frozen"
        self.assertFalse([g for g in self.run_check(dev)["gates"] if g.startswith("H1")])

    def test_h3_no_seal_or_missing_file(self):
        dev, _ = build(self.tmp)
        self.assertTrue([g for g in self.run_check(dev)["gates"] if g.startswith("H3")])
        r = self.run_check(dev, seal=self.tmp / "nope.json")
        self.assertTrue([g for g in r["gates"] if g.startswith("H3")])
        self.assertEqual(r["errors"], [])

    def test_f10_plan(self):
        dev, _ = build(self.tmp)
        plan = json.loads(REAL_PLAN.read_text())
        self.assertEqual(self.codes(self.run_check(dev, plan=plan)["errors"], "F10"), [])
        for mut, n in ((lambda p: p["stages"][0]["arms"][0].__setitem__("fixtures", 5), 1),
                       (lambda p: p["stages"][0]["arms"][1].__setitem__("fixtures", 2), 1),
                       (lambda p: p["stages"][0]["arms"][2].__setitem__("fixtures", 2), 1),
                       (lambda p: p["stages"][1]["arms"][0].__setitem__("fixtures_available", 10), 1),
                       (lambda p: p["stages"][2]["arms"][0].__setitem__("fixtures_available", 8), 1),
                       (lambda p: p["stages"][2]["arms"].clear(), 1),
                       (lambda p: p["stages"][0]["arms"].pop(1), 1)):
            p = copy.deepcopy(plan)
            mut(p)
            self.assertEqual(len(self.codes(self.run_check(dev, plan=p)["errors"], "F10")), n)
        self.assertTrue(self.codes(self.run_check(dev, plan=self.tmp / "none.json")["errors"], "F10"))

    def test_real_plan_and_real_set_agree(self):
        dev, _ = build(self.tmp)
        r = bf.check(dev, bf.load_set(REAL_SET), plan=REAL_PLAN)
        self.assertEqual(self.codes(r["errors"], "F10"), [])


class TestSeal(Base):
    def seal(self, dev, held, out=None, **kw):
        out = out or self.tmp / "seal.json"
        args = dict(storage="private bucket, folder held-out", sealed_at="2026-12-16T10:00:00Z")
        args.update(kw)
        return bf.write_seal(held, self.sd, dev, out, **args)

    def test_seal_and_check_clean(self):
        dev, held = build(self.tmp)
        s = self.seal(dev, held)
        self.assertEqual(len(s["entries"]), 14)
        self.assertEqual(s["opened_at"], None)
        self.assertEqual(s["opened_record"], None)
        self.assertEqual(s["author_note"], bf.AUTHOR_NOTE)
        lines = "".join(f"{e['id']} {e['sha256']}\n" for e in sorted(s["entries"], key=lambda e: e["id"]))
        self.assertEqual(s["root_sha256"], bf.sha256_hex(lines.encode()))
        r = bf.check(dev, self.sd, seal=self.tmp / "seal.json")
        self.assertEqual(r["errors"], [])
        self.assertTrue([g for g in r["gates"] if g.startswith("H4")])
        self.assertEqual(r["counts"]["held_out"]["confirmation"]["P"], 2)
        doc = json.loads((self.tmp / "seal.json").read_text())
        doc["opened_at"] = "2026-12-20T10:00:00Z"
        doc["opened_record"] = OPENED
        (self.tmp / "opened.json").write_text(json.dumps(doc))
        r = bf.check(dev, self.sd, seal=self.tmp / "opened.json", held_out_dir=held)
        self.assertEqual(r["errors"], [])
        self.assertFalse([g for g in r["gates"] if g.startswith(("H3", "H4"))])
        self.assertEqual(r["negatives"]["held_out"], 6)

    def test_seal_never_overwrites(self):
        dev, held = build(self.tmp)
        self.seal(dev, held)
        before = (self.tmp / "seal.json").read_bytes()
        with self.assertRaises(bf.SealError):
            self.seal(dev, held)
        self.assertEqual((self.tmp / "seal.json").read_bytes(), before)

    def test_seal_refusals(self):
        dev, held = build(self.tmp)
        for kw in ({"storage": "https://x.example/bucket"}, {"storage": "acct 0123456789abcdef0123456789abcdef"},
                   {"storage": ""}, {"sealed_at": "yesterday"}):
            with self.assertRaises(bf.SealError, msg=kw):
                self.seal(dev, held, out=self.tmp / "s2.json", **kw)
        self.assertFalse((self.tmp / "s2.json").exists())
        (held / "HO-P-1.json").unlink()
        with self.assertRaises(bf.SealError):
            self.seal(dev, held)
        self.assertFalse((self.tmp / "seal.json").exists())

    def test_seal_requires_canonical_bytes(self):
        dev, held = build(self.tmp)
        r = json.loads((held / "HO-P-1.json").read_text())
        (held / "HO-P-1.json").write_text(json.dumps(r))        # valid JSON, not the canonical form
        with self.assertRaises(bf.SealError) as c:
            self.seal(dev, held)
        self.assertTrue([e for e in c.exception.errors if "canonical" in e])

    def test_seal_record_rules(self):
        dev, held = build(self.tmp)
        d = json.loads((dev / "D-P-S1.json").read_text())
        write(held / "HO-P-1.json", rec("HO-P-1", prompt=d["prompt"], negative=dict(NEG)))     # equals a dev prompt
        with self.assertRaises(bf.SealError) as c:
            self.seal(dev, held)
        self.assertTrue(self.codes(c.exception.errors, "F5"))
        dev, held = build(self.tmp / "x") if (self.tmp / "x").mkdir() is None else None
        write(held / "HO-M-1.json", rec("HO-M-1", role="development", seal_nonce="0" * 32))
        with self.assertRaises(bf.SealError):
            self.seal(dev, held)

    def test_seal_held_out_negatives_minimum(self):
        dev, held = build(self.tmp)
        for c in "PMYRL":
            r = json.loads((held / f"HO-{c}-1.json").read_text())
            r["negative"] = None
            write(held / f"HO-{c}-1.json", r)
        with self.assertRaises(bf.SealError) as c:
            self.seal(dev, held)
        self.assertTrue([e for e in c.exception.errors if "held-out negatives" in e])

    def test_extra_held_out_file_refused(self):
        dev, held = build(self.tmp)
        write(held / "HO-P-3.json", rec("HO-P-1"))
        with self.assertRaises(bf.SealError):
            self.seal(dev, held)

    def test_f9_seal_shape(self):
        dev, held = build(self.tmp)
        good = self.seal(dev, held)
        def errs(mut):
            s = copy.deepcopy(good)
            mut(s)
            return self.codes(bf.check(dev, self.sd, seal=s)["errors"], "F9")
        self.assertEqual(errs(lambda s: None), [])
        self.assertTrue(errs(lambda s: s.__setitem__("schema", "x")))
        self.assertTrue(errs(lambda s: s.pop("author_note")))
        self.assertTrue(errs(lambda s: s.__setitem__("extra", 1)))
        self.assertTrue(errs(lambda s: s["entries"].pop()))
        self.assertTrue(errs(lambda s: s["entries"][0].__setitem__("category", "M")))
        self.assertTrue(errs(lambda s: s["entries"][0].__setitem__("sha256", "0" * 64)))   # root no longer matches
        self.assertTrue(errs(lambda s: s.__setitem__("root_sha256", "0" * 64)))
        self.assertTrue(errs(lambda s: s["entries"][1].__setitem__("tasks", ["audio"])))
        self.assertTrue(errs(lambda s: s["entries"][0].__setitem__("id", "HO-P-2")))      # repeated id
        self.assertTrue(errs(lambda s: s.__setitem__("storage", "see http://x")))
        self.assertTrue(errs(lambda s: s.__setitem__("storage", "acct " + "ab" * 16)))
        self.assertTrue(errs(lambda s: s["entries"][0].pop("bytes")))
        (self.tmp / "bad.json").write_text("{")
        self.assertTrue(self.codes(bf.check(dev, self.sd, seal=self.tmp / "bad.json")["errors"], "F9"))

    def test_f3_from_seal_entries(self):
        dev, held = build(self.tmp)
        s = self.seal(dev, held)
        s["entries"] = [e for e in s["entries"] if e["id"] != "HO-A-1"]
        s["root_sha256"] = bf._root(s["entries"])
        e = bf.check(dev, self.sd, seal=s)["errors"]
        self.assertTrue([x for x in self.codes(e, "F3") if "held-out audio" in x])

    def test_check_refuses_to_read_while_unopened(self):
        dev, held = build(self.tmp)
        s = self.seal(dev, held)
        missing = self.tmp / "does-not-exist"          # no directory at all: nothing can have been opened
        r = bf.check(dev, self.sd, seal=s, held_out_dir=missing)
        f9 = self.codes(r["errors"], "F9")
        self.assertEqual(r["errors"], f9)
        self.assertEqual(len(f9), 1)
        self.assertIn("opened_at is null", f9[0])
        self.assertTrue([g for g in r["gates"] if g.startswith("H4")])
        # and with a real folder, its files are never opened
        import builtins
        opened = []
        real = Path.read_bytes
        Path.read_bytes = lambda self_: (opened.append(self_.name), real(self_))[1]
        try:
            bf.check(dev, self.sd, seal=s, held_out_dir=held)
        finally:
            Path.read_bytes = real
        self.assertFalse([n for n in opened if n.startswith("HO-")])

    def opened_seal(self, dev, held, out=None):
        s = self.seal(dev, held, out=out)
        s["opened_at"] = "2026-12-20T10:00:00Z"
        s["opened_record"] = OPENED
        return s

    def test_tamper_detected(self):
        dev, held = build(self.tmp)
        s = self.opened_seal(dev, held)
        p = held / "HO-M-2.json"
        b = bytearray(p.read_bytes())
        i = b.index(b"held-out prompt")
        b[i] ^= 0x20                                  # one byte, same length
        p.write_bytes(bytes(b))
        e = bf.check(dev, self.sd, seal=s, held_out_dir=held)["errors"]
        self.assertTrue([x for x in e if "HO-M-2" in x and "sha256" in x])
        self.assertNotIn(MARK, "\n".join(e))

    def test_opened_checks_files(self):
        dev, held = build(self.tmp)
        s = self.opened_seal(dev, held)
        (held / "HO-Y-1.json").unlink()
        e = bf.check(dev, self.sd, seal=s, held_out_dir=held)["errors"]
        self.assertTrue([x for x in e if "HO-Y-1" in x and x.startswith("F9")])
        dev, held = build(self.tmp / "o") if (self.tmp / "o").mkdir() is None else None
        s = self.opened_seal(dev, held, out=self.tmp / "o" / "seal.json")
        # a held-out prompt equal to a development prompt, re-sealed by hand so only F5 remains
        d = json.loads((dev / "D-L-C2.json").read_text())
        r = rec("HO-L-2", prompt=d["prompt"])
        write(held / "HO-L-2.json", r)
        s2 = copy.deepcopy(s)
        for en in s2["entries"]:
            if en["id"] == "HO-L-2":
                raw = (held / "HO-L-2.json").read_bytes()
                en["bytes"], en["sha256"] = len(raw), bf.sha256_hex(raw)
        s2["root_sha256"] = bf._root(s2["entries"])
        e = bf.check(dev, self.sd, seal=s2, held_out_dir=held)["errors"]
        self.assertTrue([x for x in self.codes(e, "F5") if "HO-L-2" in x])
        self.assertNotIn(MARK, "\n".join(e))

    def test_opened_wrong_role_and_nonce(self):
        dev, held = build(self.tmp)
        r = rec("HO-P-1", prompt=MARK + " another long enough held-out prompt text for the length rule.",
                negative=dict(NEG))
        r["seal_nonce"] = "nope"
        write(held / "HO-P-1.json", r)
        doc = {"schema": bf.SEAL_SCHEMA, "sealed_at": "2026-12-16T10:00:00Z", "storage": "private", "author_note": "n",
               "entries": [], "root_sha256": "", "opened_at": "2026-12-20T10:00:00Z", "opened_record": OPENED}
        for f in sorted(held.glob("*.json")):
            p = bf.parse_id(f.stem)
            b = f.read_bytes()
            doc["entries"].append({"id": f.stem, "category": p[1], "set": bf.set_of(*p), "tasks": bf.expected_tasks(p[1]),
                                   "bytes": len(b), "sha256": bf.sha256_hex(b)})
        doc["root_sha256"] = bf._root(doc["entries"])
        e = bf.check(dev, self.sd, seal=doc, held_out_dir=held)["errors"]
        self.assertTrue([x for x in self.codes(e, "F8") if "HO-P-1" in x and "seal_nonce" in x])
        self.assertNotIn(MARK, "\n".join(e))


class TestTightening(Base):
    """Principal's additions: a reference's media fits its slot, an opening is recorded, sealing needs a sound
    development folder, and a malformed manifest is a FAIL line."""

    def test_reference_media_fits_the_slot(self):
        self.assertTrue(self.codes(self.one("D-E-2", reference=ref(media="video")), "F7"))
        r = rec("D-E-1", tasks=["image_edit", "video_edit"], duration_s=3, reference_video=ref(media="image"))
        self.assertTrue([x for x in self.codes(bf.check_record(r, self.sd), "F7") if "reference_video" in x])
        r["reference_video"] = ref(media="video")
        self.assertEqual(self.codes(bf.check_record(r, self.sd), "F7"), [])

    def test_opening_must_be_recorded_before_any_file_is_read(self):
        dev, held = build(self.tmp)
        seal = bf.build_seal(held, self.sd, dev, storage="private bucket", sealed_at="2026-12-16T10:00:00Z")
        cases = ({"opened_at": "2026-12-20T10:00:00Z", "opened_record": None},
                 {"opened_at": "soon", "opened_record": OPENED},
                 {"opened_at": None, "opened_record": OPENED})
        for change in cases:
            with self.subTest(change=change):
                doc = dict(seal, **change)
                real, opened = Path.read_bytes, []

                def spy(self_, *a, **k):
                    opened.append(self_.name)
                    return real(self_, *a, **k)
                Path.read_bytes = spy
                try:
                    e = bf.check(dev, self.sd, seal=doc, held_out_dir=held)["errors"]
                finally:
                    Path.read_bytes = real
                self.assertTrue(self.codes(e, "F9"))
                self.assertFalse([n for n in opened if n.startswith("HO-")])

    def test_seal_refuses_a_broken_development_folder(self):
        dev, held = build(self.tmp)
        (dev / "D-P-S1.json").write_text("{not json")
        with self.assertRaises(bf.SealError) as cm:
            bf.build_seal(held, self.sd, dev, storage="private bucket", sealed_at="2026-12-16T10:00:00Z")
        self.assertTrue([x for x in cm.exception.errors if "development folder" in x])

    def test_malformed_manifest_is_a_fail_line(self):
        dev, held = build(self.tmp)
        bad = dict(self.sd)
        bad["expected"] = {}
        (self.tmp / "bad-set.json").write_text(json.dumps(bad))
        import contextlib
        import io
        from eav import cli
        for argv in (["bench-plan", "fixtures-check", "--dir", str(dev), "--set", str(self.tmp / "bad-set.json")],
                     ["bench-plan", "fixtures-seal", "--held-out", str(held), "--dev", str(dev), "--set",
                      str(self.tmp / "bad-set.json"), "--out", str(self.tmp / "s.json"), "--storage", "private"]):
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                rc = cli.main(argv)
            self.assertEqual(rc, 1)
            self.assertIn("FAIL: the set manifest is malformed", buf.getvalue())
            self.assertFalse((self.tmp / "s.json").exists())


class TestCli(Base):
    def run_cli(self, *argv):
        buf = io.StringIO()
        with redirect_stdout(buf):
            try:
                rc = cli.main(["bench-plan", *argv])
            except SystemExit as e:
                rc = e.code
        return rc, buf.getvalue()

    def test_check_exit_codes(self):
        dev, held = build(self.tmp)
        rc, out = self.run_cli("fixtures-check", "--dir", str(dev), "--set", str(REAL_SET),
                               "--plan", str(REAL_PLAN))
        self.assertEqual(rc, 0, out)
        self.assertIn("freezable: no", out)
        self.assertIn("Next:", out)
        (dev / "D-P-S1.json").unlink()
        rc, out = self.run_cli("fixtures-check", "--dir", str(dev), "--set", str(REAL_SET))
        self.assertEqual(rc, 1)
        self.assertIn("ERROR F3", out)
        rc, out = self.run_cli("fixtures-check", "--dir", str(dev), "--set", str(self.tmp / "none.json"))
        self.assertEqual(rc, 1)
        self.assertIn("FAIL", out)

    def test_check_json(self):
        dev, _ = build(self.tmp)
        rc, out = self.run_cli("fixtures-check", "--dir", str(dev), "--set", str(REAL_SET), "--json")
        self.assertEqual(rc, 0)
        self.assertEqual(json.loads(out)["freezable"], False)

    def test_seal_cli_prints_no_text(self):
        dev, held = build(self.tmp)
        out_path = self.tmp / "seal.json"
        argv = ("fixtures-seal", "--held-out", str(held), "--dev", str(dev), "--set", str(REAL_SET), "--out",
                str(out_path), "--storage", "private bucket", "--sealed-at", "2026-12-16T10:00:00Z")
        rc, out = self.run_cli(*argv)
        self.assertEqual(rc, 0, out)
        self.assertNotIn(MARK, out)
        self.assertNotIn("prompt", out.lower().replace("keep the held-out records", ""))
        self.assertEqual(len(re.findall(r"^HO-", out, re.M)), 14)
        self.assertNotIn(MARK, out_path.read_text())
        rc, out = self.run_cli(*argv)                    # never overwrites
        self.assertEqual(rc, 1)
        self.assertIn("FAIL", out)
        # a refusal prints no text either
        r = json.loads((held / "HO-P-1.json").read_text())
        r["prompt"] = MARK
        write(held / "HO-P-1.json", r)
        out2 = self.tmp / "seal2.json"
        rc, out = self.run_cli(*argv[:8], str(out2), *argv[9:])
        self.assertEqual(rc, 1)
        self.assertNotIn(MARK, out)
        self.assertFalse(out2.exists())

    def test_check_held_out_cli_prints_no_text(self):
        dev, held = build(self.tmp)
        s = bf.write_seal(held, self.sd, dev, self.tmp / "seal.json", storage="private", sealed_at="2026-12-16T10:00:00Z")
        base = ("fixtures-check", "--dir", str(dev), "--set", str(REAL_SET), "--seal", str(self.tmp / "seal.json"),
                "--held-out", str(held))
        rc, out = self.run_cli(*base)
        self.assertEqual(rc, 1)                          # unopened: refused
        self.assertIn("opened_at is null", out)
        doc = json.loads((self.tmp / "seal.json").read_text())
        doc["opened_at"] = "2026-12-20T10:00:00Z"
        doc["opened_record"] = OPENED
        (self.tmp / "seal.json").write_text(json.dumps(doc))
        p = held / "HO-P-1.json"
        b = bytearray(p.read_bytes())
        b[b.index(MARK.encode())] ^= 0x20
        p.write_bytes(bytes(b))
        rc, out = self.run_cli(*base)
        self.assertEqual(rc, 1)
        self.assertIn("HO-P-1", out)
        self.assertNotIn(MARK, out)
        self.assertNotIn(MARK.lower(), out.lower())

    def test_canonical_bytes(self):
        r = {"b": "é", "a": [1]}
        self.assertEqual(bf.canonical_bytes(r), ('{\n  "a": [\n    1\n  ],\n  "b": "é"\n}\n').encode("utf-8"))

    def test_benchplan_existing_commands_still_parse(self):
        rc, out = self.run_cli("verdict", "--wins", "9", "--losses", "0", "--rater", "human", "--held-out")
        self.assertEqual(rc, 0)
        self.assertIn("clear_difference", out)


if __name__ == "__main__":
    unittest.main()
