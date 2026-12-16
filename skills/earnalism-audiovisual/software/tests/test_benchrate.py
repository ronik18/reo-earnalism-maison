"""benchrate: order seed, anonymiser, rating checks and per-arm summary. Offline; clips are synthetic test patterns.

Run `python -m tests.test_benchrate --write-dry-run` from the software folder to rewrite the two saved dry-run texts
under docs/media-studio/stack/fixtures/dry-run/ (test patterns and scripted sheets: no model, no finding)."""
import hashlib
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from eav import benchfixtures as bf
from eav import benchrate as br
from eav import cli

ROOT = Path(__file__).resolve().parents[4]
FIX = ROOT / "docs" / "media-studio" / "stack" / "fixtures"
RUBRIC, SETJ, DEV = FIX / "rubric.json", FIX / "set.json", FIX / "dev"
SCRATCH = Path("/tmp/claude-0/s/225564268549/scratchpad/benchrate-tmp")
HAVE_FF = bool(shutil.which("ffmpeg") and shutil.which("ffprobe"))
SEED = bytes(range(32))
BANNER = "SYNTHETIC DRY RUN: test patterns, scripted sheets, no model, no finding"


def mkdtemp():
    if SCRATCH.parent.is_dir():
        SCRATCH.mkdir(exist_ok=True)
        return tempfile.mkdtemp(prefix="t-", dir=SCRATCH)
    return tempfile.mkdtemp(prefix="benchrate-")


def run_cli(*argv):
    buf = io.StringIO()
    with redirect_stdout(buf):
        try:
            rc = cli.main(["bench-plan", *argv])
        except SystemExit as e:
            rc = e.code
    return rc, buf.getvalue()


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def write(p, doc):
    Path(p).write_text(json.dumps(doc), encoding="utf-8")


def seed_file(d):
    p = Path(d) / "seed.txt"
    p.write_text(SEED.hex() + "\n")
    return p


def lavfi(path, source, size="640x360", secs=6, audio=False):
    cmd = ["ffmpeg", "-nostdin", "-loglevel", "error", "-y", "-f", "lavfi", "-i", f"{source}=size={size}:rate=25"]
    if audio:
        cmd += ["-f", "lavfi", "-i", "sine=frequency=440:sample_rate=44100"]
    cmd += ["-t", str(secs), "-pix_fmt", "yuv420p", "-c:v", "libx264", "-preset", "ultrafast"]
    if audio:
        cmd += ["-c:a", "aac"]
    subprocess.run(cmd + [str(path)], check=True)


def ffprobe(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_format", "-show_streams", "-of", "json", str(path)],
                       capture_output=True, text=True, check=True)
    return json.loads(r.stdout)


def pixel(path, x, y):
    r = subprocess.run(["ffmpeg", "-nostdin", "-loglevel", "error", "-i", str(path), "-vf",
                        f"format=gray,crop=1:1:{x}:{y}", "-frames:v", "1", "-f", "rawvideo", "-"],
                       capture_output=True, check=True)
    return r.stdout[0]


# ---------------------------------------------------------------- scripted sheets (shared with the dry run)

def record(fid):
    return json.loads((DEV / f"{fid}.json").read_text(encoding="utf-8"))


def scores_for(rubric, task, rec, base=4):
    out = {}
    for d in rubric["dimensions"]:
        if task not in d["tasks"]:
            continue
        a = d["applies"]
        if a == "reference":
            out[d["id"]] = base if (rec["reference"] or rec["reference_video"]) else "na"
        elif a == "speech":
            out[d["id"]] = base if (rec["audio"] or {}).get("kind") == "narration" else "na"
        elif a == "character":
            out[d["id"]] = "na"
        else:
            out[d["id"]] = base
    return out


def take_sheet(rubric, rid, task, fid, arm="ai_blind", rater="synthetic", base=4, present=(), **over):
    rec = record(fid)
    s = {"schema": br.RATING_SCHEMA, "arm": arm, "rater": rater, "review_id": rid,
         "checklist": {c["id"]: "yes" for c in rec["checklist"]},
         "defects": {d: ("present" if d in present else "absent") for d in rubric["defects_by_task"][task]},
         "scores": scores_for(rubric, task, rec, base), "blinding_break": False, "break_note": "", "note": ""}
    s.update(over)
    return s


def pair_sheet(fid, left, right, choice, arm="ai_blind", rater="synthetic", **over):
    s = {"schema": br.PAIR_SCHEMA, "arm": arm, "rater": rater, "fixture_id": fid, "left": left, "right": right,
         "choice": choice, "reason": ""}
    s.update(over)
    return s


# ---------------------------------------------------------------- dry run

DRY_IDS = ["D-P-C1", "D-M-C1", "D-L-C1", "D-R-C1"]
DRY_SRC = ["testsrc2", "smptebars", "rgbtestsrc", "yuvtestsrc"]


def dry_run(tmp):
    """Build synthetic clips for synth_a and synth_b, run the whole pipeline and return the two output texts."""
    tmp = Path(tmp)
    rubric = json.loads(RUBRIC.read_text())
    clips = tmp / "clips"
    clips.mkdir()
    seed = seed_file(tmp)
    takes = []
    for i, fid in enumerate(DRY_IDS):
        for j, cand in enumerate(("synth_a", "synth_b")):
            p = clips / f"{fid}-{cand}.mp4"
            lavfi(p, DRY_SRC[(i + j) % 4])
            takes.append({"fixture_id": fid, "candidate": cand, "take": 1, "task": "video", "path": str(p),
                          "sha256": sha(p)})
    write(tmp / "takes.json", {"schema": br.TAKES_SCHEMA, "stage": "dry-run", "takes": takes})
    rc, _ = run_cli("order", "--seed-file", str(seed), "--ids", ",".join(DRY_IDS), "--stage", "dry-run", "--out",
                    str(tmp / "order.json"))
    assert rc == 0
    rev, key = tmp / "review", tmp / "key.json"
    rc, _ = run_cli("anonymise", "--takes", str(tmp / "takes.json"), "--seed-file", str(seed), "--order",
                    str(tmp / "order.json"), "--out-dir", str(rev), "--key-out", str(key))
    assert rc == 0
    packet = json.loads((rev / "packet.json").read_text())
    entries = json.loads(key.read_text())["entries"]
    ratings = tmp / "ratings"
    ratings.mkdir()
    n = 0
    for fx in packet["fixtures"]:
        for it in fx["items"]:
            n += 1
            sheet = take_sheet(rubric, it["review_id"], "video", fx["fixture_id"], base=(5, 4, 3, 2)[n % 4],
                               present=("CD-01",) if n % 5 == 2 else ())
            write(ratings / f"take-{it['review_id']}.json", sheet)
        pr = fx["pair"]
        write(ratings / f"pair-{fx['fixture_id']}.json",
              pair_sheet(fx["fixture_id"], pr["left"], pr["right"], ("left", "right")[int(pr["left"][1:3], 16) % 2]))
    args = ["--packet", str(rev / "packet.json"), "--rubric", str(RUBRIC), "--set", str(SETJ), "--dir", str(DEV),
            "--ratings", str(ratings)]
    rc1, chk = run_cli("ratings-check", *args)
    rc2, summ = run_cli("ratings-summary", *args, "--key", str(key))
    assert rc1 == 0 and rc2 == 0, (chk, summ)
    return f"{BANNER}\n{chk}", f"{BANNER}\n{summ}", entries


# ---------------------------------------------------------------- order and seed

class TestOrder(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def test_deterministic_and_seed_hidden(self):
        sf = seed_file(self.tmp)
        ids = ["D-P-C1", "D-M-C1", "D-L-C1", "D-R-C1", "D-X-C1", "D-Y-C1"]
        o1 = br.make_order(SEED, ids, "stage2")
        self.assertEqual(o1, br.make_order(SEED, list(reversed(ids)), "stage2"))
        self.assertEqual(sorted(o1["fixtures"]), sorted(ids))
        self.assertTrue(all(isinstance(v, bool) for v in o1["first_left"].values()))
        self.assertNotEqual((o1["fixtures"], o1["first_left"]),
                            (lambda o: (o["fixtures"], o["first_left"]))(br.make_order(SEED, ids, "stage3")))
        other = br.make_order(bytes(reversed(SEED)), ids, "stage2")
        self.assertNotEqual((o1["fixtures"], o1["first_left"]), (other["fixtures"], other["first_left"]))
        rc, out = run_cli("order", "--seed-file", str(sf), "--ids", ",".join(ids), "--stage", "stage2", "--out",
                          str(self.tmp / "o.json"))
        self.assertEqual(rc, 0)
        text = out + (self.tmp / "o.json").read_text()
        self.assertNotIn(SEED.hex(), text)
        self.assertEqual(json.loads((self.tmp / "o.json").read_text()), o1)
        self.assertEqual(o1["seed_sha256"], hashlib.sha256(SEED).hexdigest())
        rc, out = run_cli("order", "--seed-file", str(sf), "--ids", ",".join(ids), "--stage", "stage2", "--out",
                          str(self.tmp / "o.json"))
        self.assertEqual(rc, 1)
        self.assertIn("FAIL", out)

    def test_order_refusals(self):
        sf = seed_file(self.tmp)
        for ids in ("D-P-C1,D-P-C1", "nonsense", ""):
            rc, out = run_cli("order", "--seed-file", str(sf), "--ids", ids, "--stage", "s", "--out",
                              str(self.tmp / "x.json"))
            self.assertEqual(rc, 1, ids)
            self.assertIn("FAIL", out)
        bad = self.tmp / "bad.txt"
        bad.write_text("zz")
        rc, out = run_cli("order", "--seed-file", str(bad), "--ids", "D-P-C1", "--stage", "s", "--out",
                          str(self.tmp / "x.json"))
        self.assertEqual(rc, 1)

    def test_make_seed(self):
        p = self.tmp / "new-seed.txt"
        rc, out = run_cli("order-seed", "--out", str(p))
        self.assertEqual(rc, 0)
        seed = bytes.fromhex(p.read_text().strip())
        self.assertEqual(len(seed), 32)
        self.assertIn(hashlib.sha256(seed).hexdigest(), out)
        self.assertNotIn(seed.hex(), out)
        rc, out = run_cli("order-seed", "--out", str(p))
        self.assertEqual(rc, 1)
        self.assertEqual(bytes.fromhex(p.read_text().strip()), seed)
        inside = ROOT / "zz-seed-must-not-exist.txt"
        rc, out = run_cli("order-seed", "--out", str(inside))
        self.assertEqual(rc, 1)
        self.assertFalse(inside.exists())


# ---------------------------------------------------------------- anonymiser

@unittest.skipUnless(HAVE_FF, "ffmpeg not installed")
class TestAnonymise(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(mkdtemp())
        t = cls.tmp
        cls.seed = seed_file(t)
        src = t / "src"
        src.mkdir()
        lavfi(src / "wide.mp4", "smptebars", "1920x800", 3, audio=True)
        lavfi(src / "tall.mp4", "smptebars", "480x854", 3)
        lavfi(src / "norm.mp4", "testsrc2", "640x360", 3)
        subprocess.run(["ffmpeg", "-nostdin", "-loglevel", "error", "-y", "-f", "lavfi", "-i",
                        "smptebars=size=800x600", "-frames:v", "1", str(src / "still.png")], check=True)
        cls.cands = ("CAND_ALPHA", "CAND_BETA")
        rows = [("D-L-C1", "CAND_ALPHA", 1, "video", "wide.mp4"), ("D-L-C1", "CAND_BETA", 1, "video", "tall.mp4"),
                ("D-P-C1", "CAND_ALPHA", 1, "video", "norm.mp4"), ("D-E-2", "CAND_ALPHA", 1, "image_edit",
                                                                   "still.png")]
        cls.takes = [{"fixture_id": f, "candidate": c, "take": k, "task": tk, "path": str(src / p),
                      "sha256": sha(src / p)} for f, c, k, tk, p in rows]
        write(t / "takes.json", {"schema": br.TAKES_SCHEMA, "stage": "s2", "takes": cls.takes})
        run_cli("order", "--seed-file", str(cls.seed), "--ids", "D-L-C1,D-P-C1,D-E-2", "--stage", "s2", "--out",
                str(t / "order.json"))
        cls.rev, cls.key = t / "review", t / "key.json"
        cls.rc, cls.out = run_cli("anonymise", "--takes", str(t / "takes.json"), "--seed-file", str(cls.seed),
                                  "--order", str(t / "order.json"), "--out-dir", str(cls.rev), "--key-out",
                                  str(cls.key))
        cls.src = src

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def packet(self):
        return json.loads((self.rev / "packet.json").read_text())

    def test_outputs_and_no_leak(self):
        self.assertEqual(self.rc, 0, self.out)
        text = (self.rev / "packet.json").read_text() + self.out
        for c in self.cands:
            self.assertNotIn(c, text)
        self.assertNotIn(str(self.tmp), text)
        for t in self.takes:
            self.assertNotIn(t["sha256"], text)
        pk = self.packet()
        self.assertEqual([f["fixture_id"] for f in pk["fixtures"]],
                         [i for i in json.loads((self.tmp / "order.json").read_text())["fixtures"]])
        pairs = [f for f in pk["fixtures"] if "pair" in f]
        self.assertEqual([f["fixture_id"] for f in pairs], ["D-L-C1"])
        key = json.loads(self.key.read_text())["entries"]
        order = json.loads((self.tmp / "order.json").read_text())
        left = key[pairs[0]["pair"]["left"]]["candidate"]
        self.assertEqual(left, "CAND_ALPHA" if order["first_left"]["D-L-C1"] else "CAND_BETA")
        self.assertEqual(len(key), 4)
        for rid, e in key.items():
            self.assertEqual(sha(self.rev / next(f for it in sum((x["items"] for x in pk["fixtures"]), [])
                                                 if it["review_id"] == rid for f in it["files"][:1])),
                             e["review_sha256"])

    def test_video_copy_format(self):
        for it in sum((f["items"] for f in self.packet()["fixtures"]), []):
            if it["task"] != "video":
                continue
            mp4 = self.rev / it["files"][0]
            info = ffprobe(mp4)
            v = [s for s in info["streams"] if s["codec_type"] == "video"]
            self.assertEqual(len(v), 1)
            self.assertEqual((v[0]["width"], v[0]["height"], v[0]["codec_name"], v[0]["pix_fmt"]),
                             (1280, 720, "h264", "yuv420p"))
            self.assertEqual(v[0]["r_frame_rate"], "24/1")
            self.assertFalse([s for s in info["streams"] if s["codec_type"] == "audio"])
            brand = {"major_brand", "minor_version", "compatible_brands"}     # container brand, not a descriptive tag
            self.assertFalse(set(info["format"].get("tags", {})) - brand)
            # the mp4 muxer always writes these four stream fields (none says who made the clip); nothing else may appear
            self.assertFalse(set(v[0].get("tags", {})) - {"language", "handler_name", "vendor_id", "encoder"})
            sheet = ffprobe(self.rev / it["files"][-2])["streams"][0]
            strip = ffprobe(self.rev / it["files"][-1])["streams"][0]
            self.assertEqual((sheet["width"], sheet["height"]), (2560, 1080))
            self.assertEqual((strip["width"], strip["height"]), (2560, 180))
            self.assertEqual((it["width"], it["height"]), (1280, 720))

    def test_audio_split_and_original_untouched(self):
        key = json.loads(self.key.read_text())["entries"]
        wide = next(r for r, e in key.items() if e["original_sha256"] == self.takes[0]["sha256"])
        wav = self.rev / f"{wide}.wav"
        self.assertTrue(wav.is_file())
        a = ffprobe(wav)
        self.assertEqual((a["streams"][0]["sample_rate"], a["streams"][0]["channels"]), ("48000", 1))
        self.assertFalse(a["format"].get("tags"))
        self.assertEqual(sha(self.src / "wide.mp4"), self.takes[0]["sha256"])
        items = {i["review_id"]: i for i in sum((f["items"] for f in self.packet()["fixtures"]), [])}
        self.assertAlmostEqual(items[wide]["duration_s"], 3.0, delta=0.2)

    def test_wide_and_tall_are_padded_not_cropped(self):
        key = json.loads(self.key.read_text())["entries"]
        rid = {e["original_sha256"]: r for r, e in key.items()}
        wide, tall = self.rev / f"{rid[self.takes[0]['sha256']]}.mp4", self.rev / f"{rid[self.takes[1]['sha256']]}.mp4"
        self.assertLessEqual(pixel(wide, 640, 5), 20)           # top bar of padding is black
        self.assertLessEqual(pixel(wide, 640, 715), 20)
        self.assertGreater(pixel(wide, 640, 100), 60)           # picture begins just inside the padding
        self.assertGreater(pixel(wide, 3, 360), 60)             # full width kept: left edge of the picture is there
        self.assertGreater(pixel(wide, 1276, 360), 20)
        self.assertLessEqual(pixel(tall, 5, 360), 20)           # side padding is black
        self.assertLessEqual(pixel(tall, 1275, 360), 20)
        self.assertGreater(pixel(tall, 640, 360), 60)
        self.assertGreater(pixel(tall, 640, 3), 60)             # full height kept

    def test_image_copy(self):
        it = next(i for f in self.packet()["fixtures"] for i in f["items"] if i["task"] == "image_edit")
        st = ffprobe(self.rev / it["files"][0])["streams"][0]
        self.assertEqual((st["width"], st["height"], st["codec_name"]), (1280, 720, "png"))

    def test_refusals(self):
        t = self.tmp
        base = ["anonymise", "--takes", str(t / "takes.json"), "--seed-file", str(self.seed), "--order",
                str(t / "order.json")]
        inside_dir, inside_key = ROOT / "zz-review-must-not-exist", ROOT / "zz-key-must-not-exist.json"
        rc, _ = run_cli(*base, "--out-dir", str(inside_dir), "--key-out", str(t / "k2.json"))
        self.assertEqual(rc, 1)
        self.assertFalse(inside_dir.exists())
        rc, _ = run_cli(*base, "--out-dir", str(t / "rev2"), "--key-out", str(inside_key))
        self.assertEqual(rc, 1)
        self.assertFalse(inside_key.exists())
        self.assertFalse((t / "rev2").exists())
        rc, out = run_cli(*base, "--out-dir", str(t / "rev3"), "--key-out", str(self.key))   # key exists
        self.assertEqual(rc, 1)
        rc, out = run_cli(*base, "--out-dir", str(self.rev), "--key-out", str(t / "k4.json"))  # review not empty
        self.assertEqual(rc, 1)
        self.assertFalse((t / "k4.json").exists())

    def test_wrong_sha_writes_nothing(self):
        t = self.tmp
        bad = [dict(x) for x in self.takes]
        bad[2]["sha256"] = "0" * 64
        write(t / "bad-takes.json", {"schema": br.TAKES_SCHEMA, "stage": "s2", "takes": bad})
        rc, out = run_cli("anonymise", "--takes", str(t / "bad-takes.json"), "--seed-file", str(self.seed),
                          "--order", str(t / "order.json"), "--out-dir", str(t / "rev9"), "--key-out",
                          str(t / "k9.json"))
        self.assertEqual(rc, 1)
        self.assertIn("sha256", out)
        self.assertFalse((t / "rev9").exists())
        self.assertFalse((t / "k9.json").exists())


# ---------------------------------------------------------------- rating checks (no ffmpeg)

L1, L2, A1, A3, E2 = "r0000000000a1", "r0000000000a2", "r0000000000b1", "r0000000000b3", "r0000000000e2"


def hand_packet():
    return {"schema": br.PACKET_SCHEMA, "stage": "t", "seed_sha256": "0" * 64, "fixtures": [
        {"fixture_id": "D-L-C1", "items": [{"review_id": L1, "task": "video"}, {"review_id": L2, "task": "video"}],
         "pair": {"left": L1, "right": L2}},
        {"fixture_id": "D-A-1", "items": [{"review_id": A1, "task": "audio"}]},
        {"fixture_id": "D-A-3", "items": [{"review_id": A3, "task": "audio"}]},
        {"fixture_id": "D-E-2", "items": [{"review_id": E2, "task": "image_edit"}]}]}


PLAN = ROOT / "docs/media-studio/stack/benchmark-plan.json"
HO_STAGE, HO_SEED = "stage3", "ab" * 32
HO_VIDEO = ["HO-P-1", "HO-P-2", "HO-M-1", "HO-M-2", "HO-Y-1", "HO-Y-2", "HO-R-1", "HO-R-2", "HO-L-1", "HO-L-2",
            "HO-X-1", "HO-X-2"]


def held_out_envelope(folder, ids, stage=HO_STAGE, seed=HO_SEED):
    """A SYNTHETIC held-out envelope, for the binding rules only: a development record stored under each held-out id,
    a seal over those made-up records with an opening recorded, the real plan marked frozen, and an order file.
    No real held-out text exists in the repository and none is read."""
    setdoc = json.loads(SETJ.read_text())
    folder.mkdir()
    entries = []
    for eid in bf.expected_held_out_ids(setdoc):
        role, cat, code = bf.parse_id(eid)
        rec = record("D-L-C1")
        rec["id"], rec["role"] = eid, "held_out"
        raw = bf.canonical_bytes(rec)
        if eid in ids:
            (folder / f"{eid}.json").write_bytes(raw)
        entries.append({"id": eid, "category": cat, "set": bf.set_of(role, cat, code),
                        "tasks": bf.expected_tasks(cat), "bytes": len(raw), "sha256": bf.sha256_hex(raw)})
    seal = {"schema": bf.SEAL_SCHEMA, "sealed_at": "2026-01-01T00:00:00Z", "storage": "synthetic test storage",
            "author_note": "synthetic test seal", "entries": entries, "root_sha256": bf._root(entries),
            "opened_at": "2026-01-02T00:00:00Z", "opened_record": "synthetic test opening"}
    plan = json.loads(PLAN.read_text())
    plan["status"] = "frozen"
    order = {"schema": br.ORDER_SCHEMA, "stage": stage, "seed_sha256": seed, "fixtures": list(ids),
             "first_left": {i: True for i in ids}}
    return {"seal": seal, "plan": plan, "order": order, "dir": folder}


TASK_OF = {L1: ("video", "D-L-C1"), L2: ("video", "D-L-C1"), A1: ("audio", "D-A-1"), A3: ("audio", "D-A-3"),
           E2: ("image_edit", "D-E-2")}


class Sheets(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.rubric = json.loads(RUBRIC.read_text())
        self.n = 0
        self.packet = hand_packet()
        self.dir = DEV

    def put(self, doc, name=None):
        self.n += 1
        (self.tmp / (name or f"s{self.n:03d}.json")).write_text(json.dumps(doc), encoding="utf-8")

    def take(self, rid, **over):
        task, fid = TASK_OF[rid]
        return take_sheet(self.rubric, rid, task, fid, **over)

    def check(self):
        return br.check_ratings(self.packet, self.rubric, json.loads(SETJ.read_text()), self.dir, self.tmp)

    def rules(self):
        return sorted({e.split(":")[0] for e in self.check()["errors"]})


class TestRules(Sheets):
    def test_valid(self):
        self.put(self.take(L1))
        self.put(self.take(A1, arm="owner"))
        self.put(self.take(A3, arm="owner"))
        self.put(self.take(E2))
        self.put(pair_sheet("D-L-C1", L1, L2, "left"))
        r = self.check()
        self.assertEqual((r["errors"], r["gates"]), ([], []))
        self.assertEqual((len(r["take_sheets"]), len(r["pair_sheets"])), (4, 1))

    def test_r1_shape(self):
        self.put({"schema": "wrong/1"})
        self.put(self.take(L1, junk=1))
        (self.tmp / "z.json").write_text("not json")
        self.put(self.take(L1, arm="alien"))
        r = self.check()
        self.assertEqual({e.split(":")[0] for e in r["errors"]}, {"R1"})
        self.assertEqual(len(r["errors"]), 4)

    def test_r2_unknown_review_id(self):
        self.put(self.take(L1, review_id="r00000000dead"))
        self.put(pair_sheet("D-X-C1", L1, L2, "left"))
        self.assertEqual(self.rules(), ["R2"])
        self.assertEqual(len(self.check()["errors"]), 2)

    def test_r3_checklist_keys(self):
        s = self.take(L1)
        s["checklist"].pop("c1")
        self.put(s)
        s2 = self.take(L2)
        s2["checklist"]["c9"] = "yes"
        self.put(s2)
        s3 = self.take(E2)
        s3["checklist"]["c1"] = "maybe"
        self.put(s3)
        r = self.check()
        self.assertEqual(self.rules(), ["R3"])
        self.assertEqual(len(r["errors"]), 3)

    def test_r4_defect_keys(self):
        s = self.take(L1)
        s["defects"].pop("CD-03")
        self.put(s)
        s = self.take(E2)
        s["defects"]["CD-07"] = "absent"     # image edit has no CD-07
        self.put(s)
        s = self.take(L2)
        s["defects"]["CD-01"] = "maybe"
        self.put(s)
        self.assertEqual(self.rules(), ["R4"])
        self.assertEqual(len(self.check()["errors"]), 3)

    def test_r5_score_keys(self):
        s = self.take(L1)
        s["scores"].pop("Q4")
        s["scores"]["A1"] = 3
        self.put(s)
        self.assertEqual(self.rules(), ["R5"])

    def test_r6_score_values(self):
        cases = [(L1, "Q1", "na"), (L1, "Q1", 6), (L1, "Q1", 0), (L1, "Q1", True), (L1, "Q1", 3.5),
                 (L1, "Q3", 4),          # no reference on D-L-C1: must be na
                 (E2, "Q3", "na"),       # D-E-2 has a reference: must be 1..5
                 (A1, "A1", "na"),       # narration: must be 1..5
                 (A3, "A1", 4)]          # sfx: must be na
        for i, (rid, dim, val) in enumerate(cases):
            for f in self.tmp.glob("*.json"):
                f.unlink()
            s = self.take(rid, arm="owner")
            s["scores"][dim] = val
            self.put(s)
            r = self.check()
            self.assertEqual([e.split(":")[0] for e in r["errors"]], ["R6"], (rid, dim, val, r["errors"]))
        for f in self.tmp.glob("*.json"):
            f.unlink()
        for val in ("na", 1, 5):             # character may be either
            s = self.take(L1, rater=f"x{val}")
            s["scores"]["Q6"] = val
            self.put(s)
        self.assertEqual(self.check()["errors"], [])

    def test_r7_ai_blind_audio(self):
        self.put(self.take(A1, arm="ai_blind"))
        self.assertEqual(self.rules(), ["R7"])

    def test_r8_text_length(self):
        self.put(self.take(L1, note="x" * 201))
        self.put(pair_sheet("D-L-C1", L1, L2, "left", reason="y" * 201))
        self.assertEqual(self.rules(), ["R8"])
        self.assertEqual(len(self.check()["errors"]), 2)
        for f in self.tmp.glob("*.json"):
            f.unlink()
        self.put(self.take(L1, note="x" * 200))
        self.assertEqual(self.check()["errors"], [])

    def test_r9_blinding_break(self):
        self.put(self.take(L1, blinding_break=True, break_note=""))
        self.assertEqual(self.rules(), ["R9"])
        for f in self.tmp.glob("*.json"):
            f.unlink()
        self.put(self.take(L1, blinding_break=True, break_note="a logo in the corner"))
        self.assertEqual(self.check()["errors"], [])

    def test_r10_duplicates(self):
        self.put(self.take(L1))
        self.put(self.take(L1))
        self.put(pair_sheet("D-L-C1", L1, L2, "left"))
        self.put(pair_sheet("D-L-C1", L1, L2, "right"))
        r = self.check()
        self.assertEqual(self.rules(), ["R10"])
        self.assertEqual(len(r["errors"]), 2)
        self.put(self.take(L1, rater="someone else"))      # another rater is not a duplicate
        self.assertEqual(len(self.check()["errors"]), 2)

    def test_r11_pair(self):
        self.put(pair_sheet("D-L-C1", L2, L1, "left"))               # swapped sides
        self.put(pair_sheet("D-L-C1", L1, L2, "middle", rater="b"))  # bad choice
        self.put(pair_sheet("D-A-1", A1, A3, "left", rater="c"))     # fixture without a pair
        self.assertEqual(self.rules(), ["R11", "R2"])

    def test_held_out_record_is_a_gate(self):
        self.packet = {"schema": br.PACKET_SCHEMA, "stage": "t", "seed_sha256": "0" * 64, "fixtures": [
            {"fixture_id": "HO-P-1", "items": [{"review_id": "r0000000000f1", "task": "video"}]}]}
        s = take_sheet(self.rubric, "r0000000000f1", "video", "D-L-C1")   # keys of a real record, id from the packet
        s["checklist"] = {"c1": "yes", "zz": "no"}                         # unchecked: no record for HO-P-1
        self.put(s)
        r = self.check()
        self.assertEqual(r["errors"], [])
        self.assertEqual(len(r["gates"]), 1)
        self.assertIn("record not available: checklist keys not checked", r["gates"][0])
        rc, out = self.cli_check()
        self.assertEqual(rc, 0)
        self.assertIn("GATE G1", out)

    def cli_check(self):
        write(self.tmp.parent / "pk-rules.json", self.packet)
        try:
            return run_cli("ratings-check", "--packet", str(self.tmp.parent / "pk-rules.json"), "--rubric",
                           str(RUBRIC), "--set", str(SETJ), "--dir", str(DEV), "--ratings", str(self.tmp))
        finally:
            (self.tmp.parent / "pk-rules.json").unlink()

    def test_cli_exit_codes_and_malformed(self):
        self.put(self.take(A1, arm="ai_blind"))
        rc, out = self.cli_check()
        self.assertEqual(rc, 1)
        self.assertIn("ERROR R7", out)
        rc, out = run_cli("ratings-check", "--packet", str(self.tmp / "nope.json"), "--rubric", str(RUBRIC),
                          "--set", str(SETJ), "--dir", str(DEV), "--ratings", str(self.tmp))
        self.assertEqual(rc, 1)
        self.assertTrue(out.startswith("FAIL"))
        self.assertNotIn("Traceback", out)


# ---------------------------------------------------------------- summary

def key_for(entries, stage="t", seed="0" * 64):
    return {"schema": br.KEY_SCHEMA, "stage": stage, "seed_sha256": seed,
            "entries": {rid: {"fixture_id": f, "candidate": c, "take": 1, "original_sha256": "1" * 64,
                              "review_sha256": "2" * 64} for rid, (f, c) in entries.items()}}


class TestSummary(Sheets):
    def setUp(self):
        super().setUp()
        self.entries = {L1: ("D-L-C1", "cand_a"), L2: ("D-L-C1", "cand_b"), A1: ("D-A-1", "cand_a"),
                        A3: ("D-A-3", "cand_a"), E2: ("D-E-2", "cand_b")}

        self.env = None

    def key(self):
        return key_for(self.entries, self.packet["stage"], self.packet["seed_sha256"])

    def summary(self):
        r = self.check()
        self.assertEqual(r["errors"], [])
        binding = None
        if r["role"] == "held_out":
            binding = br.bind_held_out(r, json.loads(SETJ.read_text()), self.dir, seal=self.env["seal"],
                                       plan=self.env["plan"], order=self.env["order"])
        s = br.summarise(r, self.key(), self.rubric, binding)
        return s, br.render_summary(s)

    def test_acceptance_visual_branch(self):
        self.put(self.take(L1))                              # accepted
        self.put(self.take(L2, present=("CD-01",)))          # defect present: not accepted
        s, _ = self.summary()
        a, b = s["arms"]["ai_blind"]["candidates"]["cand_a"], s["arms"]["ai_blind"]["candidates"]["cand_b"]
        self.assertEqual((a["takes_rated"], a["accepted"], a["takes_with_critical_defect"]), (1, 1, 0))
        self.assertEqual((b["takes_rated"], b["accepted"], b["takes_with_critical_defect"]), (1, 0, 1))
        for f in self.tmp.glob("*.json"):
            f.unlink()
        for q, ok in (("Q1", 2), ("Q8", 2), ("Q4", 1), ("Q1", 3), ("Q8", 3)):
            for f in self.tmp.glob("*.json"):
                f.unlink()
            sh = self.take(L1)
            sh["scores"][q] = {2: 2, 1: 1, 3: 3}[ok]
            sh["defects"]["CD-04"] = "unclear"                # unclear is never counted as present
            self.put(sh)
            acc = self.summary()[0]["arms"]["ai_blind"]["candidates"]["cand_a"]["accepted"]
            self.assertEqual(acc, 1 if (q in ("Q4",) or ok == 3) else 0, (q, ok))

    def test_only_take_one_counts(self):
        self.put(self.take(L1))                              # take 1 of cand_a: accepted
        self.put(self.take(L2))                              # a re-roll of cand_a in this test's key
        k = key_for({**self.entries, L1: ("D-L-C1", "cand_a"), L2: ("D-L-C1", "cand_a")})
        k["entries"][L2]["take"] = 2
        r = self.check()
        self.assertEqual(r["errors"], [])
        s = br.summarise(r, k, self.rubric)
        a = s["arms"]["ai_blind"]
        self.assertEqual((a["candidates"]["cand_a"]["takes_rated"], a["candidates"]["cand_a"]["accepted"]), (1, 1))
        self.assertEqual(a["rerolls_rated_not_counted"], 1)
        self.assertIn("re-rolls rated but not counted (take 1 decides): 1", br.render_summary(s))

    def test_acceptance_audio_branch(self):
        self.put(self.take(A1, arm="owner"))
        sh = self.take(A3, arm="owner")
        sh["scores"]["A4"] = 2
        self.put(sh)
        sh = self.take(A3, arm="owner", rater="o2")
        sh["scores"]["A2"] = 1                              # A2 and Q-dimensions play no part
        self.put(sh)
        s, _ = self.summary()
        c = s["arms"]["owner"]["candidates"]["cand_a"]
        self.assertEqual((c["takes_rated"], c["accepted"]), (2, 1))   # A1 take accepted; A3 take is 1 of 2: not
        sh = self.take(A1, arm="owner", rater="o3", present=("CD-12",))
        self.put(sh)

    def test_majority_reduction(self):
        for r, present in (("a", ()), ("b", ("CD-01",)), ("c", ())):
            self.put(self.take(L1, rater=r, present=present))     # 2 of 3 accept
        for r, present in (("a", ()), ("b", ("CD-01",))):
            self.put(self.take(L2, rater=r, present=present))     # 1 of 2: strict majority needed, so not
        s, _ = self.summary()
        c = s["arms"]["ai_blind"]["candidates"]
        self.assertEqual((c["cand_a"]["accepted"], c["cand_a"]["takes_with_critical_defect"]), (1, 0))
        self.assertEqual((c["cand_b"]["accepted"], c["cand_b"]["takes_with_critical_defect"]), (0, 0))

    def test_pair_majority_and_ties(self):
        for r, ch in (("a", "left"), ("b", "left"), ("c", "right")):
            self.put(pair_sheet("D-L-C1", L1, L2, ch, rater=r))
        p = self.summary()[0]["arms"]["ai_blind"]["pairs"][0]
        self.assertEqual((p["wins_a"], p["wins_b"], p["ties"]), (1, 0, 0))
        for f in self.tmp.glob("*.json"):
            f.unlink()
        for r, ch in (("a", "left"), ("b", "right")):
            self.put(pair_sheet("D-L-C1", L1, L2, ch, rater=r))
        p = self.summary()[0]["arms"]["ai_blind"]["pairs"][0]
        self.assertEqual((p["wins_a"], p["wins_b"], p["ties"]), (0, 0, 1))

    def test_arms_never_pooled(self):
        self.put(self.take(L1, arm="owner", rater="me"))
        self.put(self.take(L1, arm="ai_blind", rater="ai", present=("CD-01",)))
        self.put(pair_sheet("D-L-C1", L1, L2, "left", arm="owner", rater="me"))
        self.put(pair_sheet("D-L-C1", L1, L2, "right", arm="ai_blind", rater="ai"))
        s, text = self.summary()
        o, a = s["arms"]["owner"], s["arms"]["ai_blind"]
        self.assertEqual(o["candidates"]["cand_a"]["takes_rated"], 1)
        self.assertEqual(a["candidates"]["cand_a"]["takes_rated"], 1)
        self.assertEqual((o["candidates"]["cand_a"]["accepted"], a["candidates"]["cand_a"]["accepted"]), (1, 0))
        self.assertEqual((o["pairs"][0]["wins_a"], a["pairs"][0]["wins_a"]), (1, 0))
        self.assertIn("owner (one person's preference)", text)
        self.assertIn("AI-blind (AI-assessed, from sampled frames; not human preference)", text)
        self.assertLess(text.index("owner (one"), text.index("AI-blind (AI"))
        self.assertIn("not tested", text)
        self.assertFalse(s["across_arms"])                    # development fixtures: no cross-arm finding
        low = text.lower()
        for word in ("better", "winner", "rank 1", "best"):
            self.assertNotIn(word, low)

    def test_development_pairs_never_clear(self):
        # eight pairs, all one way, but on development fixtures: no verdict word at all
        pk = {"schema": br.PACKET_SCHEMA, "stage": "t", "seed_sha256": "0" * 64, "fixtures": []}
        ent = {}
        dev_ids = [f"D-{c}-{k}" for c in "PMYR" for k in ("C1", "C2")]
        for i, fid in enumerate(dev_ids, 1):
            l, r = f"r{i:012x}", f"r{i + 100:012x}"
            pk["fixtures"].append({"fixture_id": fid, "items": [{"review_id": l, "task": "video"},
                                                                 {"review_id": r, "task": "video"}],
                                   "pair": {"left": l, "right": r}})
            ent[l], ent[r] = (fid, "cand_a"), (fid, "cand_b")
            self.put(pair_sheet(fid, l, r, "left"))
        self.packet, self.entries = pk, ent
        s, text = self.summary()
        self.assertNotIn("CLEAR DIFFERENCE", text)
        self.assertIn("development fixtures: not a finding", text)
        self.assertEqual(s["arms"]["ai_blind"]["pairs"][0]["verdict"]["verdict"], "no_clear_difference")

    def _held_out(self, wins_a, total=8, arm="ai_blind", takes=True):
        """Eight held-out pairs inside a valid synthetic envelope (see held_out_envelope)."""
        ids = HO_VIDEO[:total]
        pk = {"schema": br.PACKET_SCHEMA, "stage": HO_STAGE, "seed_sha256": HO_SEED, "fixtures": []}
        ent = {}
        for i, fid in enumerate(ids, 1):
            l, r = f"r{i:012x}", f"r{i + 100:012x}"
            pk["fixtures"].append({"fixture_id": fid, "items": [{"review_id": l, "task": "video"},
                                                                 {"review_id": r, "task": "video"}],
                                   "pair": {"left": l, "right": r}})
            ent[l], ent[r] = (fid, "cand_a"), (fid, "cand_b")
            self.put(pair_sheet(fid, l, r, "left" if i <= wins_a else "right", arm=arm))
            if takes:
                self.put(take_sheet(self.rubric, l, "video", "D-L-C1", arm=arm))
                self.put(take_sheet(self.rubric, r, "video", "D-L-C1", arm=arm))
        if self.env is None:
            self.env = held_out_envelope(self.tmp.parent / (self.tmp.name + "-held"), ids)
            self.addCleanup(shutil.rmtree, self.env["dir"], True)
            self.dir = self.env["dir"]
        self.packet, self.entries = pk, ent
        return self.summary()

    def _held_out_cli(self, *extra, drop=()):
        """Run the real command on the current held-out packet; returns (rc, out)."""
        base = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, base, True)
        for name, doc in (("packet", self.packet), ("key", self.key()), ("seal", self.env["seal"]),
                          ("plan", self.env["plan"]), ("order", self.env["order"])):
            write(base / f"{name}.json", doc)
        argv = ["ratings-summary", "--packet", str(base / "packet.json"), "--key", str(base / "key.json"),
                "--rubric", str(RUBRIC), "--set", str(SETJ), "--dir", str(self.dir), "--ratings", str(self.tmp)]
        for name in ("seal", "plan", "order"):
            if name not in drop:
                argv += [f"--{name}", str(base / f"{name}.json")]
        return run_cli(*argv, *extra)

    def assertNoFinding(self, rc, out, rule):
        self.assertEqual(rc, 1, out)
        self.assertIn(rule, out)
        self.assertNotIn("CLEAR DIFFERENCE", out)
        self.assertNotIn("clear_difference", out)
        self.assertNotIn("Traceback", out)

    def test_held_out_cli_valid_envelope_is_clear(self):
        self._held_out(8)
        rc, out = self._held_out_cli()
        self.assertEqual(rc, 0, out)
        self.assertIn("CLEAR DIFFERENCE", out)
        self.assertIn("held-out confirmation: stage stage3; seal root", out)
        rc, out = self._held_out_cli("--json")
        doc = json.loads(out)
        self.assertEqual(doc["role"], "held_out")
        self.assertEqual(doc["binding"]["seal_root_sha256"], self.env["seal"]["root_sha256"])

    def test_b0_held_out_without_seal_plan_or_order(self):
        self._held_out(8)
        for name in ("seal", "plan", "order"):
            self.assertNoFinding(*self._held_out_cli(drop=(name,)), "B0")
        r = self.check()
        with self.assertRaises(br.RateError):
            br.summarise(r, self.key(), self.rubric)                       # the pure function refuses too
        with self.assertRaises(br.RateError):
            br.summarise(r, self.key(), self.rubric, {"held_out": True})   # a hand-made binding is not enough

    def test_b2_unopened_or_altered_seal(self):
        self._held_out(8)
        self.env["seal"]["opened_at"] = self.env["seal"]["opened_record"] = None
        self.assertNoFinding(*self._held_out_cli(), "B2")
        self.env["seal"]["opened_at"], self.env["seal"]["opened_record"] = "2026-01-02T00:00:00Z", "x"
        self.env["seal"]["root_sha256"] = "0" * 64
        self.assertNoFinding(*self._held_out_cli(), "B2")

    def test_b3_plan_not_frozen_or_stage_not_confirmation(self):
        self._held_out(8)
        self.env["plan"]["status"] = "draft"
        self.assertNoFinding(*self._held_out_cli(), "B3")
        self.env["plan"]["status"] = "frozen"
        for stage in ("stage1", "screening", "t"):                         # a real non-confirmation stage, and names
            self.packet["stage"] = self.env["order"]["stage"] = stage
            self.assertNoFinding(*self._held_out_cli(), "B3")

    def test_b4_order_for_another_seed_stage_or_fixtures(self):
        self._held_out(8)
        for k, v in (("seed_sha256", "cd" * 32), ("stage", "stage2"), ("fixtures", HO_VIDEO[:7])):
            keep = self.env["order"][k]
            self.env["order"][k] = v
            self.assertNoFinding(*self._held_out_cli(), "B4")
            self.env["order"][k] = keep

    def test_b5_record_missing_or_not_the_sealed_one(self):
        self._held_out(8)
        f = self.dir / "HO-P-1.json"
        f.write_bytes(f.read_bytes() + b" ")
        self.assertNoFinding(*self._held_out_cli(), "B5")
        f.unlink()
        self.assertNoFinding(*self._held_out_cli(), "B5")

    def test_b6_pair_without_take_sheets(self):
        with self.assertRaises(br.RateError) as cm:
            self._held_out(8, takes=False)
        self.assertIn("B6", str(cm.exception))
        self.assertNoFinding(*self._held_out_cli(), "B6")

    def test_b1_key_of_another_packet(self):
        self._held_out(8)
        r = self.check()
        for stage, seed in (("stage3", "cd" * 32), ("t", HO_SEED)):
            with self.assertRaises(br.RateError) as cm:
                br.summarise(r, key_for(self.entries, stage, seed), self.rubric)
            self.assertIn("B1", str(cm.exception))
        ent = dict(self.entries)
        ent.pop(next(iter(ent)))
        with self.assertRaises(br.RateError) as cm:
            br.summarise(r, key_for(ent, HO_STAGE, HO_SEED), self.rubric)
        self.assertIn("B1", str(cm.exception))

    def test_packet_identity_is_checked_before_anything_is_claimed(self):
        """The audit's envelope (BR-001): made-up HO ids, a one-character seed hash, a screening stage."""
        self._held_out(8)
        good = json.loads(json.dumps(self.packet))
        cases = []
        p = json.loads(json.dumps(good)); p["seed_sha256"] = "0"; cases.append((p, "P1"))
        p = json.loads(json.dumps(good)); p["stage"] = "bad stage"; cases.append((p, "P1"))
        p = json.loads(json.dumps(good)); p["fixtures"][2]["fixture_id"] = "HO-P-3"; cases.append((p, "P2"))
        p = json.loads(json.dumps(good)); p["fixtures"][2]["fixture_id"] = "HO-Q-1"; cases.append((p, "P2"))
        p = json.loads(json.dumps(good)); p["fixtures"][1]["fixture_id"] = "HO-P-1"; cases.append((p, "P3"))
        p = json.loads(json.dumps(good))
        p["fixtures"][1]["items"][0]["review_id"] = p["fixtures"][0]["items"][0]["review_id"]; cases.append((p, "P3"))
        p = json.loads(json.dumps(good)); p["fixtures"][0]["items"][0]["review_id"] = "x1"; cases.append((p, "P3"))
        p = json.loads(json.dumps(good)); p["fixtures"][0]["pair"]["right"] = p["fixtures"][0]["pair"]["left"]
        cases.append((p, "P3"))
        p = json.loads(json.dumps(good)); p["fixtures"][0]["fixture_id"] = "D-L-C1"; cases.append((p, "P4"))
        for pk, rule in cases:
            self.packet = pk
            with self.assertRaises(br.RateError) as cm:
                self.check()
            self.assertIn(rule, str(cm.exception))
            self.assertNoFinding(*self._held_out_cli(), rule)
        self.packet = good
        rc, out = self._held_out_cli()
        self.assertEqual(rc, 0, out)

    def test_audit_envelope_br001_is_refused(self):
        """Eight pair-only sheets on HO-P-1..8 with stage 'screening' and seed hash '0': no finding, exit 1."""
        pk = {"schema": br.PACKET_SCHEMA, "stage": "screening", "seed_sha256": "0", "fixtures": []}
        ent = {}
        for i in range(1, 9):
            fid, l, r = f"HO-P-{i}", f"r{i:012x}", f"r{i + 100:012x}"
            pk["fixtures"].append({"fixture_id": fid, "items": [{"review_id": l, "task": "video"},
                                                                 {"review_id": r, "task": "video"}],
                                   "pair": {"left": l, "right": r}})
            ent[l], ent[r] = (fid, "cand_a"), (fid, "cand_b")
            self.put(pair_sheet(fid, l, r, "left"))
        base = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, base, True)
        write(base / "packet.json", pk)
        write(base / "key.json", key_for(ent, "screening", "0"))
        rc, out = run_cli("ratings-summary", "--packet", str(base / "packet.json"), "--key", str(base / "key.json"),
                          "--rubric", str(RUBRIC), "--set", str(SETJ), "--dir", str(DEV), "--ratings", str(self.tmp))
        self.assertNoFinding(rc, out, "P1")
        self.assertIn("P2", out)

    def test_held_out_eight_of_eight_is_clear(self):
        s, text = self._held_out(8)
        self.assertIn("CLEAR DIFFERENCE", text)
        self.assertNotIn("NO CLEAR DIFFERENCE", text)
        self.assertIn("AI-assessed preference (not human preference)", text)
        self.assertNotIn("development fixtures", text)

    def test_held_out_seven_of_eight_is_not(self):
        s, text = self._held_out(7)
        self.assertIn("NO CLEAR DIFFERENCE", text)
        self.assertNotIn("development fixtures", text)

    def test_arms_in_opposite_directions_block_a_clear_result(self):
        _, _ = self._held_out(8, arm="owner")
        for i, fid in enumerate(HO_VIDEO[:8], 1):
            l, r = f"r{i:012x}", f"r{i + 100:012x}"
            self.put(pair_sheet(fid, l, r, "right", arm="ai_blind"))
            self.put(take_sheet(self.rubric, l, "video", "D-L-C1", arm="ai_blind"))
            self.put(take_sheet(self.rubric, r, "video", "D-L-C1", arm="ai_blind"))
        s, text = self.summary()
        self.assertEqual(s["arms"]["owner"]["pairs"][0]["verdict"]["verdict"], "clear_difference")
        self.assertEqual(s["across_arms"][0]["verdict"], "no_clear_difference")
        self.assertIn("opposite directions", text)

    def test_summary_refuses_on_errors(self):
        self.put(self.take(A1, arm="ai_blind"))
        write(self.tmp.parent / "pk-s.json", self.packet)
        write(self.tmp.parent / "key-s.json", self.key())
        try:
            rc, out = run_cli("ratings-summary", "--packet", str(self.tmp.parent / "pk-s.json"), "--key",
                              str(self.tmp.parent / "key-s.json"), "--rubric", str(RUBRIC), "--set", str(SETJ),
                              "--dir", str(DEV), "--ratings", str(self.tmp))
        finally:
            (self.tmp.parent / "pk-s.json").unlink()
            (self.tmp.parent / "key-s.json").unlink()
        self.assertEqual(rc, 1)
        self.assertIn("ERROR R7", out)
        self.assertNotIn("candidate", out.lower().replace("candidates", ""))


@unittest.skipUnless(HAVE_FF, "ffmpeg not installed")
class TestDryRun(unittest.TestCase):
    def test_dry_run(self):
        tmp = Path(mkdtemp())
        self.addCleanup(shutil.rmtree, tmp, True)
        chk, summ, entries = dry_run(tmp)
        self.assertTrue(chk.startswith(BANNER) and summ.startswith(BANNER))
        self.assertNotIn("ERROR", chk)
        self.assertIn("synth_a", summ)
        self.assertIn("development fixtures: not a finding", summ)
        self.assertNotIn("CLEAR DIFFERENCE", summ)
        self.assertEqual(len(entries), 8)


def write_dry_run_outputs():
    tmp = Path(mkdtemp())
    try:
        chk, summ, _ = dry_run(tmp)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    out = FIX / "dry-run"
    out.mkdir(exist_ok=True)
    (out / "ratings-check.txt").write_text(chk.rstrip("\n") + "\n", encoding="utf-8")
    (out / "ratings-summary.txt").write_text(summ.rstrip("\n") + "\n", encoding="utf-8")
    print(f"written: {out}/ratings-check.txt and ratings-summary.txt")


if __name__ == "__main__":
    if "--write-dry-run" in sys.argv:
        write_dry_run_outputs()
    else:
        unittest.main()
