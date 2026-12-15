"""split-takes (one take per same-voice run) and the ElevenLabs credit ledger (reserve/settle).

ElevenLabs plan Task 1 (docs/superpowers/plans/2026-11-30-elevenlabs-narration.md; design §5.2, §6, §7).
No network, no credits: the ledger is a local JSON file and the takes are text files."""
import contextlib
import hashlib
import io
import json
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from eav import cli, eleven

REPO = Path(__file__).resolve().parents[4]
THAKURDA = REPO / "production" / "audiovisual" / "thakurda"
SUBHAJIT = "j5PhP1QJv2DvlhRv3mEv"
ROSTER = {
    "schema": "eav.voices/2", "engine": "elevenlabs", "model": "eleven_v3", "status": "chosen",
    "bn": {"narrator": {"voice_id": SUBHAJIT, "voice_name": "Subhajit – Grounded Bengali Storyteller", "settings": {},
                           "cps": 10.6},
           "male": [{"voice_id": "MaleOneVoiceId00001", "voice_name": "Male one", "settings": {}},
                    {"voice_id": "MaleTwoVoiceId00002", "voice_name": "Male two", "settings": {}}],
           "female": [{"voice_id": "FemaleOneVoiceId001", "voice_name": "Female one", "settings": {}},
                      {"voice_id": "FemaleTwoVoiceId002", "voice_name": "Female two", "settings": {}}]},
    "en": {"narrator": {"voice_id": "XdbTvfQSkW1sgZYKdZdF", "voice_name": "Sakshi – Warm Bedtime Storyteller",
                        "settings": {"speed": 1.08}, "cps": 10.4}, "male": [], "female": []}}


ALLOWANCE = 441650          # the live account's limit on 3 Dec 2026 (rates.json elevenlabs_monthly_credits)


def run(*argv):
    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
        code = cli.main([str(a) for a in argv])
    return code, out.getvalue()


class _Tmp(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="eav-eleven-"))
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.roster = self.tmp / "voices-elevenlabs.json"
        self.roster.write_text(json.dumps(ROSTER, ensure_ascii=False), encoding="utf-8")
        patcher = mock.patch.object(eleven, "ROSTER", self.roster)
        patcher.start()
        self.addCleanup(patcher.stop)


class MonthlyCreditsTest(unittest.TestCase):
    def test_monthly_credits_reads_rates(self):
        self.assertEqual(eleven.monthly_credits({"elevenlabs_monthly_credits": 441650}), 441650)

    def test_monthly_credits_fails_closed(self):
        for bad in (None, True, 0, -1, "441650", 441650.0, 2_000_000):
            rates = {} if bad is None else {"elevenlabs_monthly_credits": bad}
            with self.subTest(bad=bad), self.assertRaises(ValueError) as cm:
                eleven.monthly_credits(rates)
            self.assertIn("elevenlabs_monthly_credits", str(cm.exception))


class SplitTakesTest(_Tmp):
    """ঠাকুর্দ্দা: the production record, plan and cast copied (read-only) into a scratch root."""

    def setUp(self):
        super().setUp()
        if not (THAKURDA / "specs" / "cast.json").is_file():
            self.skipTest("the thakurda production root is not in this checkout")
        self.root = self.tmp / "thakurda"
        (self.root / "specs").mkdir(parents=True)
        rec = json.loads((THAKURDA / "record.json").read_text(encoding="utf-8"))
        (self.root / "record.json").write_text(json.dumps(
            {"schema": rec["schema"], "created_at": rec["created_at"], "title_slug": rec["title_slug"],
             "source": rec["source"], "artifacts": [], "events": []}, ensure_ascii=False), encoding="utf-8")
        for name in ("plan.json", "source.json", "specs/cast.json"):
            shutil.copy(THAKURDA / name, self.root / name)

    def _split(self, out="takes"):
        code, text = run("split-takes", "film-01", "--root", self.root, "--assign-voices")
        self.assertEqual(code, 0, text)
        code, text = run("split-takes", "film-01", "--root", self.root, "--out", self.root / out,
                         "--min-s", 20, "--max-s", 45, "--cps", 10.6, "--author", "রবীন্দ্রনাথ ঠাকুর",
                         "--closing", "সমাপ্ত")
        self.assertEqual(code, 0, text)
        return json.loads((self.root / out / "takes-plan.json").read_text(encoding="utf-8"))

    def test_split_keeps_speakers_apart(self):
        plan = self._split()
        holding = [t for t in plan["takes"] if any(s["unit_key"] == "f01s005-008" for s in t["spans"])]
        self.assertEqual(len(holding), 2, holding)
        nar = next(t for t in holding if t["role"] == "narrator")
        kailas = next(t for t in holding if t["role"] == "character")
        self.assertEqual(kailas["speaker"], "কৈলাস বাবু")
        self.assertEqual(nar["voice"], "narrator")
        self.assertNotEqual(kailas["voice"], "narrator")
        self.assertIn({"unit_key": "f01s005-008", "segment": 1}, kailas["spans"])
        self.assertTrue(kailas["text"].startswith("ভাল ত?"))
        self.assertNotIn("ভাল ত?", nar["text"])
        self.assertTrue(nar["text"].endswith("সৃষ্টি হইত;"))
        script = (self.root / "takes" / f"{kailas['take_id']}.txt").read_text(encoding="utf-8")
        self.assertEqual(script.strip(), kailas["text"])
        for t in plan["takes"]:   # never across a speaker change
            self.assertEqual(len({t["voice"]}), 1)
        for k in eleven.FRAME_UNITS:
            self.assertTrue((self.root / "takes" / "frames" / f"{k}.txt").is_file(), k)
        self.assertEqual(plan["schema"], "eav.takes-plan/1")
        self.assertEqual(plan["voices"]["narrator"]["voice_id"], SUBHAJIT)
        self.assertTrue(plan["job_draft"].startswith("narration-elevenlabs-"))
        for key in ("cast_sha256", "cast_voices_sha256", "roster_sha256"):
            self.assertRegex(plan[key], r"^[0-9a-f]{64}$")
        code, text = run("split-takes", "film-01", "--root", self.root, "--out", self.root / "takes",
                         "--author", "রবীন্দ্রনাথ ঠাকুর", "--closing", "সমাপ্ত")
        self.assertEqual(code, 2, text)   # never overwrites
        self.assertIn("overwr", text)

    def test_split_joins_back_exactly(self):
        plan = self._split()
        rec = json.loads((self.root / "plan.json").read_text(encoding="utf-8"))
        for sc in rec["plan"]["films"][0]["scenes"]:
            text, _ = eleven.scene_text(sc, rec["language"])
            takes = [t for t in plan["takes"] if t["scene"] == sc["scene_id"]]
            self.assertTrue(takes, sc["scene_id"])
            self.assertEqual("".join(t["join_before"] + t["text"] for t in takes), text, sc["scene_id"])
            for t in takes:
                script = (self.root / "takes" / f"{t['take_id']}.txt").read_text(encoding="utf-8")
                self.assertEqual(script, t["text"] + "\n")
                self.assertEqual(t["chars"], len(t["text"]))

    def test_narrator_runs_within_bounds(self):
        """Ruling of 30 Nov: 45 s is the hard maximum; a take under 20 s only where no cut at the same sentence ends
        keeps every part of its run within 20-45 s; never a piece under 8 s split off (joined, up to 50 s)."""
        plan = self._split()
        takes = plan["takes"]
        rec = json.loads((self.root / "plan.json").read_text(encoding="utf-8"))
        runs = []
        for i, t in enumerate(takes):
            self.assertAlmostEqual(t["est_s"], round(t["chars"] / 10.6, 1))
            if t["role"] != "narrator":
                continue
            if i and takes[i - 1]["scene"] == t["scene"] and takes[i - 1]["voice"] == "narrator":
                runs[-1].append(t)
            else:
                runs.append([t])
        for run_ in runs:
            secs = [t["est_s"] for t in run_]
            if len(run_) == 1:
                continue     # a whole run: bounded by dialogue or the scene
            self.assertTrue(all(s >= 8 for s in secs), secs)
            self.assertTrue(all(s <= 50 or len(eleven.sentences(t["text"])) == 1 for s, t in zip(secs, run_)), secs)
            if all(20 <= s <= 45 or len(eleven.sentences(t["text"])) == 1 for s, t in zip(secs, run_)):
                continue
            text = run_[0]["text"] + "".join(t["join_before"] + t["text"] for t in run_[1:])
            self.assertFalse(_in_range_cut_exists(text, 10.6, 20, 45), [t["take_id"] for t in run_])
        f7 = [t["est_s"] for t in takes if t["scene"] == "f01s007"]
        self.assertEqual(f7, [15.6, 32.5])    # 48.2 s, no cut keeps both within 20-45 s

    def test_frames_are_never_invented_or_altered(self):
        code, text = run("split-takes", "--assign-voices", "film-01", "--root", self.root)
        self.assertEqual(code, 0, text)
        base = ("split-takes", "film-01", "--root", self.root, "--cps", 10.6)
        code, text = run(*base, "--out", self.root / "a", "--author", "রবীন্দ্রনাথ ঠাকুর")
        self.assertEqual(code, 2, text)
        self.assertIn("--closing", text)
        self.assertFalse((self.root / "a").exists())
        code, text = run(*base, "--out", self.root / "b", "--closing", "সমাপ্ত")
        self.assertEqual(code, 2, text)       # the source names no author
        self.assertIn("--author", text)
        code, text = run(*base, "--out", self.root / "c", "--author", "রবীন্দ্রনাথ ঠাকুর", "--closing", "সমাপ্ত")
        self.assertEqual(code, 0, text)
        got = {k: (self.root / "c" / "frames" / f"{k}.txt").read_text(encoding="utf-8") for k in eleven.FRAME_UNITS}
        self.assertEqual(got, {"title": "ঠাকুর্দ্দা\n", "author": "রবীন্দ্রনাথ ঠাকুর\n", "closing": "সমাপ্ত\n"})
        self.assertFalse(hasattr(eleven, "CLOSING"))

    def test_moved_words_need_redo(self):
        """Fix round 2: a re-split with another --cps renumbers the takes (f01s023-t02 becomes f01s023-t03); the
        same words in the same voice, generated or issued under any take id, are refused without --redo."""
        a = self._split("a")
        code, text = run("split-takes", "film-01", "--root", self.root, "--out", self.root / "b", "--cps", 9.0,
                         "--author", "রবীন্দ্রনাথ ঠাকুর", "--closing", "সমাপ্ত")
        self.assertEqual(code, 0, text)
        b = json.loads((self.root / "b" / "takes-plan.json").read_text(encoding="utf-8"))
        old = next(t for t in a["takes"] if t["take_id"] == "f01s023-t02")
        new = next(t for t in b["takes"] if t["take_id"] == "f01s023-t03")
        self.assertEqual((old["text"], old["voice"]), (new["text"], new["voice"]))
        ledger = self.tmp / "ledger.json"
        for name, tid in (("a", "f01s023-t02"), ("b", "f01s023-t03")):
            d = self.tmp / f"batch-{name}"
            d.mkdir()
            shutil.copy(self.root / name / f"{tid}.txt", d / f"{tid}.txt")
        rates = self.tmp / "rates.json"
        rates.write_text(json.dumps({"elevenlabs_monthly_credits": ALLOWANCE}), encoding="utf-8")
        common = ("--ledger", ledger, "--remaining", 300000, "--rates", rates)
        code, out = run("eleven", "reserve", "--plan", self.root / "a" / "takes-plan.json", "--scripts",
                        self.tmp / "batch-a", *common)
        self.assertEqual(code, 0, out)
        sha = hashlib.sha256(old["text"].encode("utf-8")).hexdigest()
        code, out = run("eleven", "issue", "--ledger", ledger, "--take", "f01s023-t02", "--script-sha256", sha)
        self.assertEqual(code, 0, out)
        for _ in range(2):      # issued, then generated
            code, out = run("eleven", "reserve", "--plan", self.root / "b" / "takes-plan.json", "--scripts",
                            self.tmp / "batch-b", *common)
            self.assertEqual(code, 2, out)
            self.assertIn("f01s023-t02", out)
            code, out = run("eleven", "settle", "--ledger", ledger, "--take", "f01s023-t02", "--script-sha256", sha,
                            "--generation-id", "g-1", "--flow-id", "f", "--session-id", "s",
                            "--credits", len(old["text"]), "--usage-after", 50000)
        code, out = run("eleven", "reserve", "--plan", self.root / "b" / "takes-plan.json", "--scripts",
                        self.tmp / "batch-b", *common, "--redo", "f01s023-t03=owner:re-split")
        self.assertEqual(code, 0, out)

    def test_assign_voices_deterministic(self):
        code, text = run("split-takes", "film-01", "--root", self.root, "--assign-voices")
        self.assertEqual(code, 0, text)
        path = self.root / "specs" / "cast-voices.json"
        first = path.read_bytes()
        data = json.loads(first)
        self.assertEqual(data["schema"], "eav.cast-voices/1")
        self.assertEqual(data["speakers"]["কৈলাস বাবু"], "male-1")    # most dialogue characters
        self.assertEqual(data["speakers"]["কুসুম"], "female-1")
        cast = json.loads((self.root / "specs" / "cast.json").read_text(encoding="utf-8"))
        self.assertEqual(set(data["speakers"]), {s["speaker"] for u in cast["units"].values() for s in u
                                                 if s["role"] == "character"})
        code, text = run("split-takes", "film-01", "--root", self.root, "--assign-voices")
        self.assertEqual(code, 2, text)                                 # written once
        path.unlink()
        code, text = run("split-takes", "film-01", "--root", self.root, "--assign-voices")
        self.assertEqual(code, 0, text)
        self.assertEqual(path.read_bytes(), first)                      # same inputs, same file

    def test_assign_rule_alternates_and_keeps_neighbours_apart(self):
        lines = [("s1", "A", 100), ("s1", "B", 50), ("s2", "C", 10), ("s2", "D", 10), ("s3", "C", 5),
                 ("s3", "E", 5), ("s4", "F", 1)]
        got = eleven.assign_speakers([(sc, sp, "male", n) for sc, sp, n in lines])
        self.assertEqual(got["A"], "male-1")
        self.assertEqual(got["B"], "male-2")
        self.assertNotEqual(got["C"], got["D"])
        self.assertNotEqual(got["E"], got["C"])   # design §5.2: the previous line in the same scene
        self.assertEqual(got["F"], "male-2")       # no neighbour: alternation 1, 2, 1, 2 (C, D, E, F)
        got = eleven.assign_speakers([(sc, sp, "male", n) for sc, sp, n in
                                      [("s1", "A", 100), ("s1", "B", 50), ("s2", "C", 10), ("s2", "D", 10),
                                       ("s3", "E", 5), ("s3", "C", 5)]])
        self.assertEqual(got["E"], "male-1")       # only the previous line counts: E speaks before C in s3


def _chunks_secs(text, cps):
    from eav import passages
    return [len(c.strip()) / cps for c, _ in passages._chunks(text)], [c for c, _ in passages._chunks(text)]


def _in_range_cut_exists(text, cps, lo, hi):
    """Is there a cut at the sentence ends split_passages uses with every part within lo..hi (a single long
    sentence allowed)?"""
    _, chunks = _chunks_secs(text, cps)
    ok = [True] + [False] * len(chunks)
    for j in range(1, len(chunks) + 1):
        for i in range(j):
            s = len("".join(chunks[i:j]).strip()) / cps
            if ok[i] and (lo <= s <= hi or (j - i == 1 and s > hi)):
                ok[j] = True
    return ok[-1]


def _sent(seconds, n, cps=10.0):
    """A Bengali sentence of about `seconds` at `cps`, unique by n."""
    head = f"বাক্য {n:03d} "
    return head + "ক" * max(1, round(seconds * cps) - len(head) - 1) + "।"


class CutNarrationTest(unittest.TestCase):
    """Ruling of 30 Nov on the narrator take length (min 20, max 45, floor 8, ceiling 50)."""

    def _cut(self, secs):
        text = " ".join(_sent(s, i) for i, s in enumerate(secs))
        parts = eleven.cut_narration(text, cps=10.0, min_s=20, max_s=45)
        self.assertEqual("".join(parts), text)
        return [round(len(p.strip()) / 10.0) for p in parts]

    def test_short_take_only_when_no_in_range_cut(self):
        self.assertEqual(self._cut([39, 9]), [39, 9])        # 48 s together: a 9 s take beats passing 45 s
        self.assertEqual(self._cut([14, 14, 14]), [42])
        parts = self._cut([25, 25, 25])
        self.assertTrue(all(p <= 45 for p in parts), parts)

    def test_never_splits_off_under_8s_and_never_passes_50(self):
        self.assertEqual(self._cut([40, 5]), [45])
        self.assertEqual(self._cut([44, 4]), [48])           # joined: up to 5 s over 45
        self.assertEqual(self._cut([30, 30, 6]), [30, 36])
        self.assertEqual(self._cut([48, 4]), [48, 4])        # 52 s would pass the 50 s ceiling
        self.assertEqual(self._cut([60]), [60])              # one long sentence stays whole


def _plan(takes, job="narration-elevenlabs-0000aaaa", lang="bn", title="t", frames=()):
    """takes: [(take_id, text)] or [(take_id, text, role, voice)]."""
    voices = {"narrator": ROSTER[lang]["narrator"], "male-1": ROSTER["bn"]["male"][0]}
    rows = []
    for i, t in enumerate(takes):
        tid, text, role, voice = (tuple(t) + ("narrator", "narrator"))[:4]
        rows.append({"take_id": tid, "scene": tid.split("-")[0], "voice": voice, "role": role,
                     "speaker": "কৈলাস বাবু" if role == "character" else None, "spans": [], "text": text,
                     "join_before": "" if i == 0 else " ", "chars": len(text), "est_s": round(len(text) / 10.6, 1)})
    return {"schema": "eav.takes-plan/1", "job_draft": job, "title_slug": title, "edition_id": f"ed-{title}",
            "source_revision": "rev-1", "source_sha256": "c" * 64, "model": "eleven_v3",
            "language": lang, "voices": voices, "takes": rows,
            "frames": [{"take_id": f"frame-{k}", "frame": k, "voice": "narrator", "text": v, "chars": len(v)}
                       for k, v in frames],
            "cast_sha256": None, "cast_voices_sha256": None, "roster_sha256": "0" * 64}


def _sentences(n, start=0):
    return " ".join(f"বাক্য নম্বর {start + i:04d} এখানে শেষ।" for i in range(n))


def _sha(script):
    return hashlib.sha256(script.strip().encode("utf-8")).hexdigest()


POSSIBLY = ("possibly generated: settle with the actual credits shown in ElevenLabs history, or release with "
            "--reason")


class LedgerTest(_Tmp):
    def setUp(self):
        super().setUp()
        self.ledger = self.tmp / "elevenlabs-ledger.json"
        self.rates = self.tmp / "rates.json"
        self.rates.write_text(json.dumps({"elevenlabs_monthly_credits": ALLOWANCE}), encoding="utf-8")

    def _write(self, name, takes, scripts=None, frames=(), **kw):
        d = self.tmp / name
        d.mkdir()
        plan = _plan(takes, frames=frames, **kw)
        p = d / "takes-plan.json"
        p.write_text(json.dumps(plan, ensure_ascii=False), encoding="utf-8")
        for t in takes:
            tid, text = t[0], t[1]
            (d / f"{tid}.txt").write_text((scripts or {}).get(tid, text) + "\n", encoding="utf-8")
        for k, v in frames:
            (d / "frames").mkdir(exist_ok=True)
            (d / "frames" / f"{k}.txt").write_text((scripts or {}).get(f"frame-{k}", v) + "\n", encoding="utf-8")
        return p, d

    def _reserve(self, plan, scripts, remaining=300000, *extra):
        return run("eleven", "reserve", "--ledger", self.ledger, "--plan", plan, "--scripts", scripts,
                   "--remaining", remaining, "--rates", self.rates, *extra)

    def _settle(self, take, credits, gen, script, *extra, usage=50000):
        return run("eleven", "settle", "--ledger", self.ledger, "--take", take, "--generation-id", gen,
                   "--flow-id", "flow-1", "--session-id", "sess-1", "--credits", credits,
                   "--usage-after", usage, "--script-sha256", _sha(script), *extra)

    def _rows(self):
        return json.loads(self.ledger.read_text(encoding="utf-8"))["rows"]

    def test_reserve_prints_billed_characters_and_writes_rows(self):
        text = _sentences(3)
        plan, d = self._write("a", [("f01s001-t01", text)], {"f01s001-t01": "[warmly] " + text})
        code, out = self._reserve(plan, d)
        self.assertEqual(code, 0, out)
        self.assertIn(f"{len('[warmly] ' + text)} billed characters", out)
        self.assertIn(_sha("[warmly] " + text), out)       # the hash settle must quote
        row, = self._rows()
        self.assertEqual((row["status"], row["round"], row["reason"]), ("reserved", 1, "first"))
        self.assertEqual(row["chars"], len("[warmly] " + text))
        self.assertRegex(row["key"], r"^[0-9a-f]{64}$")
        self.assertEqual(row["voice_id"], SUBHAJIT)
        self.assertEqual((row["edition_id"], row["source_sha256"]), ("ed-t", "c" * 64))
        self.assertRegex(row["takes_plan_sha256"], r"^[0-9a-f]{64}$")
        code, out = self._reserve(plan, d)     # resume-safe: an open reservation is not doubled
        self.assertEqual(code, 0, out)
        self.assertEqual(len(self._rows()), 1)

    def test_reserve_refuses_changed_words(self):
        text = _sentences(2)
        plan, d = self._write("a", [("f01s001-t01", text)], {"f01s001-t01": text.replace("এখানে", "ওখানে", 1)})
        code, out = self._reserve(plan, d)
        self.assertEqual(code, 2, out)
        self.assertFalse(self.ledger.exists())

    def test_dialogue_and_frame_scripts_are_checked(self):
        text = _sentences(1)
        plan, d = self._write("a", [("f01s001-t01", text, "character", "male-1")],
                              {"frame-closing": "শেষ হলো"}, frames=[("closing", "সমাপ্ত")])
        code, out = self._reserve(plan, d)
        self.assertEqual(code, 2, out)
        self.assertIn("frame-closing", out)

    def test_reserve_refuses_duplicate_key(self):
        text = _sentences(2)
        plan, d = self._write("a", [("f01s001-t01", text)])
        self.assertEqual(self._reserve(plan, d)[0], 0)
        code, out = self._settle("f01s001-t01", len(text), "gen-1", text)
        self.assertEqual(code, 0, out)
        code, out = self._reserve(plan, d)
        self.assertEqual(code, 2, out)
        self.assertIn("already generated", out)
        self.assertEqual(len(self._rows()), 1)
        code, out = self._reserve(plan, d, 300000, "--redo", "f01s001-t01=owner:too fast")
        self.assertEqual(code, 0, out)
        row = self._rows()[-1]
        self.assertEqual((row["round"], row["reason"]), (2, "redo:owner:too fast"))

    def test_another_title_saying_the_same_frame_is_not_already_generated(self):
        """Two titles by one author share the spoken author and closing frames in one voice: the first title's
        generated frame never blocks the second title's first take (same key, other title and edition)."""
        text = _sentences(1)
        plan, d = self._write("a", [("f01s001-t01", text)], frames=[("closing", "সমাপ্ত।")], title="t")
        self.assertEqual(self._reserve(plan, d)[0], 0)
        self.assertEqual(self._settle("frame-closing", len("সমাপ্ত।"), "gen-t", "সমাপ্ত।")[0], 0)
        plan2, d2 = self._write("b", [("f01s001-t01", _sentences(1, 5))], frames=[("closing", "সমাপ্ত।")],
                                title="u", job="narration-elevenlabs-0000bbbb")
        code, out = self._reserve(plan2, d2)
        self.assertEqual(code, 0, out)
        mine = [r for r in self._rows() if r["title"] == "u" and r["take_id"] == "frame-closing"]
        self.assertEqual([(r["status"], r["round"], r["reason"]) for r in mine], [("reserved", 1, "first")])

    def test_resplit_cannot_charge_twice(self):
        """Review C1: a re-split (new random job_draft) of the same title, edition, take id and voice keeps the
        "already generated" check and the round count."""
        text = _sentences(2)
        plan, d = self._write("a", [("f01s001-t01", "[sad] " + text)], job="narration-elevenlabs-aaaa")
        plan = Path(plan)
        plan.write_text(plan.read_text(encoding="utf-8").replace('"[sad] ', '"'), encoding="utf-8")
        (d / "f01s001-t01.txt").write_text("[sad] " + text + "\n", encoding="utf-8")
        self.assertEqual(self._reserve(plan, d)[0], 0)
        self.assertEqual(self._settle("f01s001-t01", len("[sad] " + text), "g-a", "[sad] " + text)[0], 0)
        plan2, d2 = self._write("b", [("f01s001-t01", text)], {"f01s001-t01": "[happy] " + text},
                                job="narration-elevenlabs-bbbb")
        code, out = self._reserve(plan2, d2)
        self.assertEqual(code, 2, out)             # the probe: was reserved as round 1 "first"
        self.assertIn("already generated", out)
        code, out = self._reserve(plan2, d2, 300000, "--redo", "f01s001-t01=owner:brighter")
        self.assertEqual(code, 0, out)
        self.assertEqual([(r["job_draft"][-4:], r["round"], r["reason"]) for r in self._rows()],
                         [("aaaa", 1, "first"), ("bbbb", 2, "redo:owner:brighter")])
        self.assertEqual(self._settle("f01s001-t01", len("[happy] " + text), "g-b", "[happy] " + text)[0], 0)
        plan3, d3 = self._write("c", [("f01s001-t01", text)], {"f01s001-t01": "[warmly] " + text},
                                job="narration-elevenlabs-cccc")
        self.assertEqual(self._reserve(plan3, d3, 300000, "--redo", "f01s001-t01=tail")[0], 0)
        self.assertEqual(self._settle("f01s001-t01", len("[warmly] " + text), "g-c", "[warmly] " + text)[0], 0)
        plan4, d4 = self._write("e", [("f01s001-t01", text)], job="narration-elevenlabs-eeee")
        code, out = self._reserve(plan4, d4, 300000, "--redo", "f01s001-t01=tail")
        self.assertEqual(code, 2, out)
        self.assertIn("round 4", out)
        # after the owner listens and approves one more take in their own words, exactly one take passes the cap
        code, out = self._reserve(plan4, d4, 300000, "--owner-round", "f01s001-t01=approve the fourth take")
        self.assertEqual(code, 2, out)                                 # --owner-round alone, without --redo, refused
        self.assertIn("needs --redo", out)
        code, out = self._reserve(plan4, d4, 300000, "--redo", "f01s001-t01=owner:fix",
                                  "--owner-round", "f01s001-t01=approve the fourth take")
        self.assertEqual(code, 0, out)
        last = self._rows()[-1]
        self.assertEqual((last["round"], last["owner_round"]), (4, "approve the fourth take"))
        self.assertEqual(self._settle("f01s001-t01", len(text), "g-e", text)[0], 0)
        plan5, d5 = self._write("f", [("f01s001-t01", text)], {"f01s001-t01": "[calm] " + text},
                                job="narration-elevenlabs-ffff")
        code, out = self._reserve(plan5, d5, 300000, "--redo", "f01s001-t01=tail")
        self.assertEqual(code, 2, out)                                 # the grant was for one take only
        self.assertIn("round 5", out)

    def test_score_never_emits_a_redo_that_reserve_refuses(self):
        """score and eleven reserve --redo share the take cap: at 1, 2 and 3 takes the score's action for a
        flagged line is `redo` exactly when reserve --redo accepts a new take."""
        from eav import quality
        text = _sentences(2)
        plan, d = self._write("a", [("f01s001-t01", text)])
        self.assertEqual(self._reserve(plan, d)[0], 0)
        self.assertEqual(self._settle("f01s001-t01", len(text), "gen-1", text)[0], 0)
        for takes in (1, 2, 3):
            res = {"flagged": [{"unit_key": "u", "flags": [{"category": "dropout", "detail": ""}]}]}
            quality.apply_redo_history(res, {"u": takes - 1}, {}, max_rounds=eleven.REDO_ROUNDS)
            code, out = self._reserve(plan, d, 300000, "--redo", "f01s001-t01=dropout")
            self.assertEqual(res["flagged"][0]["action"] == "redo", code == 0, (takes, out))
            if code == 0:
                self.assertEqual(self._settle("f01s001-t01", len(text), f"gen-{takes + 1}", text)[0], 0)
        self.assertEqual(res["flagged"][0]["action"], "listen")

    def test_retagged_moved_words_need_redo(self):
        """Re-review N1: the same words under a new take id, tagged differently ([sad] then [happy]), are refused
        without --redo and go through with it, as a redo of the earlier take."""
        text = _sentences(2)
        plan, d = self._write("a", [("x-t01", text)], {"x-t01": "[sad] " + text}, job="narration-elevenlabs-da")
        self.assertEqual(self._reserve(plan, d)[0], 0)
        self.assertEqual(run("eleven", "issue", "--ledger", self.ledger, "--take", "x-t01",
                             "--script-sha256", _sha("[sad] " + text))[0], 0)
        plan2, d2 = self._write("b", [("x-t02", text)], {"x-t02": "[happy] " + text}, job="narration-elevenlabs-db")
        code, out = self._reserve(plan2, d2)
        self.assertEqual(code, 2, out)
        self.assertIn("x-t01", out)
        self.assertEqual(self._settle("x-t01", len("[sad] " + text), "g-1", "[sad] " + text)[0], 0)
        code, out = self._reserve(plan2, d2)
        self.assertEqual(code, 2, out)          # generated now: still refused
        code, out = self._reserve(plan2, d2, 300000, "--redo", "x-t02=owner:re-split")
        self.assertEqual(code, 0, out)
        row = self._rows()[-1]
        self.assertEqual((row["take_id"], row["round"], row["reason"], row["redo_of"]),
                         ("x-t02", 2, "redo:owner:re-split", {"take_id": "x-t01", "job_draft": "narration-elevenlabs-da"}))
        self.assertEqual(row["words_sha256"], self._rows()[0]["words_sha256"])
        self.assertNotEqual(row["script_sha256"], self._rows()[0]["script_sha256"])

    def test_reserve_refuses_round_4(self):
        text = _sentences(2)
        plan, d = self._write("a", [("f01s001-t01", text)])
        self.assertEqual(self._reserve(plan, d)[0], 0)
        self.assertEqual(self._settle("f01s001-t01", len(text), "gen-1", text)[0], 0)
        for n in (2, 3):
            code, out = self._reserve(plan, d, 300000, "--redo", "f01s001-t01=duration,tail")
            self.assertEqual(code, 0, out)
            self.assertEqual(self._settle("f01s001-t01", len(text), f"gen-{n}", text)[0], 0)
        code, out = self._reserve(plan, d, 300000, "--redo", "f01s001-t01=duration")
        self.assertEqual(code, 2, out)
        self.assertIn("round 4", out)
        self.assertEqual([r["round"] for r in self._rows()], [1, 2, 3])

    def test_issued_row_refuses_rerun(self):
        """Review I1: a reservation marked issued just before the ElevenLabs call is never offered again."""
        text = _sentences(2)
        plan, d = self._write("a", [("f01s001-t01", text)])
        self.assertEqual(self._reserve(plan, d)[0], 0)
        code, out = run("eleven", "issue", "--ledger", self.ledger, "--take", "f01s001-t01",
                        "--script-sha256", _sha(text))
        self.assertEqual(code, 0, out)
        self.assertEqual(self._rows()[0]["status"], "issued")
        code, out = run("eleven", "issue", "--ledger", self.ledger, "--take", "f01s001-t01",
                        "--script-sha256", _sha(text))
        self.assertEqual(code, 2, out)         # issued once
        for script in (text, "[happy] " + text):   # the same script, or an edited one
            (d / "f01s001-t01.txt").write_text(script + "\n", encoding="utf-8")
            code, out = self._reserve(plan, d)
            self.assertEqual(code, 2, out)
            self.assertIn(POSSIBLY, " ".join(out.split()))
            self.assertNotIn("generate", out.replace("possibly generated", "").replace("ElevenLabs", ""))
        self.assertEqual([r["status"] for r in self._rows()], ["issued"])
        code, out = run("eleven", "release", "--ledger", self.ledger, "--take", "f01s001-t01",
                        "--script-sha256", _sha(text))
        self.assertEqual(code, 2, out)         # --reason is required
        code, out = run("eleven", "release", "--ledger", self.ledger, "--take", "f01s001-t01",
                        "--script-sha256", _sha(text), "--reason", "not in ElevenLabs history")
        self.assertEqual(code, 0, out)
        code, out = self._reserve(plan, d)
        self.assertEqual(code, 0, out)
        self.assertEqual([r["status"] for r in self._rows()], ["released", "reserved"])

    def test_issued_row_can_be_settled(self):
        text = _sentences(2)
        plan, d = self._write("a", [("f01s001-t01", text)])
        self.assertEqual(self._reserve(plan, d)[0], 0)
        self.assertEqual(run("eleven", "issue", "--ledger", self.ledger, "--take", "f01s001-t01",
                             "--script-sha256", _sha(text))[0], 0)
        self.assertEqual(self._settle("f01s001-t01", len(text), "gen-1", text)[0], 0)
        self.assertEqual(self._rows()[0]["status"], "generated")

    def test_settle_matches_script_hash(self):
        """Review I2: settle records the generation on the row of the script that was generated, or refuses."""
        text = _sentences(2)
        plan, d = self._write("a", [("f01s001-t01", text)], {"f01s001-t01": "[sad] " + text})
        self.assertEqual(self._reserve(plan, d)[0], 0)
        (d / "f01s001-t01.txt").write_text("[happy] " + text + "\n", encoding="utf-8")
        code, out = self._reserve(plan, d)
        self.assertEqual(code, 0, out)
        self.assertEqual([r["status"] for r in self._rows()], ["released", "reserved"])    # the release path
        batches = json.loads(self.ledger.read_text(encoding="utf-8"))["batches"]
        self.assertEqual(batches[0]["status"], "released")    # review M7: a batch left with no open row is closed
        code, out = self._settle("f01s001-t01", len("[sad] " + text), "g-old", "[sad] " + text)
        self.assertEqual(code, 2, out)          # not the open row's script
        code, out = self._settle("f01s001-t01", len(text), "g-x", "something else")
        self.assertEqual(code, 2, out)
        self.assertEqual([r["status"] for r in self._rows()], ["released", "reserved"])
        code, out = self._settle("f01s001-t01", len("[happy] " + text), "g-new", "[happy] " + text)
        self.assertEqual(code, 0, out)
        self.assertEqual(self._rows()[1]["generation_id"], "g-new")

    def test_settle_job_draft_disambiguates(self):
        text = _sentences(2)
        p1, d1 = self._write("a", [("f01s001-t01", text)], job="narration-elevenlabs-1111", title="t1")
        p2, d2 = self._write("b", [("f01s001-t01", text)], job="narration-elevenlabs-2222", title="t2")
        self.assertEqual(self._reserve(p1, d1)[0], 0)
        self.assertEqual(self._reserve(p2, d2)[0], 0)
        code, out = self._settle("f01s001-t01", len(text), "g-1", text)
        self.assertEqual(code, 2, out)
        self.assertIn("--job-draft", out)
        code, out = self._settle("f01s001-t01", len(text), "g-1", text, "--job-draft", "narration-elevenlabs-2222")
        self.assertEqual(code, 0, out)
        self.assertEqual([r["status"] for r in self._rows()], ["reserved", "generated"])

    def test_reserve_refuses_stray_script_and_bad_redo(self):
        text = _sentences(2)
        plan, d = self._write("a", [("f01s001-t01", text)])
        (d / "f01s009-t01.txt").write_text(text + "\n", encoding="utf-8")
        code, out = self._reserve(plan, d)
        self.assertEqual(code, 2, out)
        self.assertIn("f01s009-t01.txt", out)
        (d / "f01s009-t01.txt").unlink()
        code, out = self._reserve(plan, d, 300000, "--redo", "f01s001-t01=tail")
        self.assertEqual(code, 2, out)          # never generated
        self.assertIn("never been generated", out)
        code, out = self._reserve(plan, d, 300000, "--redo", "f01s002-t01=tail")
        self.assertEqual(code, 2, out)          # no script for it
        code, out = self._reserve(plan, d, 300000, "--redo", "f01s001-t01")
        self.assertEqual(code, 2, out)          # no reason
        self.assertFalse(self.ledger.exists())

    def test_softly_may_open_a_character_take_only(self):
        """Ruling of 30 Nov: [softly] may open a dialogue take; a narrator take keeps the voice rule."""
        text = _sentences(1)
        plan, d = self._write("a", [("f01s001-t01", text, "character", "male-1")],
                              {"f01s001-t01": "[softly] " + text})
        code, out = self._reserve(plan, d)
        self.assertEqual(code, 0, out)
        plan, d = self._write("b", [("f01s002-t01", text)], {"f01s002-t01": "[softly] " + text},
                              job="narration-elevenlabs-0000bbbb")
        code, out = self._reserve(plan, d)
        self.assertEqual(code, 2, out)
        self.assertIn("softly", out)
        plan, d = self._write("c", [("f01s003-t01", text, "character", "male-1")],
                              {"f01s003-t01": "[softly] [sad] " + text}, job="narration-elevenlabs-0000cccc")
        code, out = self._reserve(plan, d)
        self.assertEqual(code, 2, out)          # still at most one audio tag per sentence

    def test_reserve_respects_floor(self):
        takes = [(f"f01s001-t{i:02d}", _sentences(30, 100 * i)) for i in range(1, 7)]
        while sum(len(t) for _, t in takes) < 6000:
            takes.append((f"f01s001-t{len(takes) + 1:02d}", _sentences(5, 1000 + len(takes))))
        total = sum(len(t) for _, t in takes)
        self.assertLessEqual(total, 6400)
        plan, d = self._write("a", takes)
        code, out = self._reserve(plan, d, 20000)
        self.assertEqual(code, 2, out)
        self.assertIn("15000", out.replace(",", ""))
        self.assertFalse(self.ledger.exists())
        code, out = self._reserve(plan, d, 15000 + total)
        self.assertEqual(code, 0, out)

    def test_reserve_refuses_stale_remaining(self):
        """Review M5: --remaining above what the last settled usage leaves of the monthly credits is stale, unless
        the operator confirms the monthly reset."""
        text = _sentences(2)
        plan, d = self._write("a", [("f01s001-t01", text)])
        self.assertEqual(self._reserve(plan, d)[0], 0)
        self.assertEqual(self._settle("f01s001-t01", len(text), "gen-1", text, usage=100000)[0], 0)
        left = ALLOWANCE - 100000
        plan2, d2 = self._write("b", [("f01s002-t01", _sentences(2, 50))], job="narration-elevenlabs-0000bbbb")
        code, out = self._reserve(plan2, d2, left + 1)
        self.assertEqual(code, 2, out)
        self.assertIn("--reset-confirmed", out)
        self.assertIn("441650", out.replace(",", ""))
        self.assertEqual(self._reserve(plan2, d2, left)[0], 0)
        plan3, d3 = self._write("c", [("f01s003-t01", _sentences(2, 80))], job="narration-elevenlabs-0000cccc")
        code, out = self._reserve(plan3, d3, ALLOWANCE, "--reset-confirmed")
        self.assertEqual(code, 0, out)
        self.assertTrue(json.loads(self.ledger.read_text(encoding="utf-8"))["batches"][-1]["reset_confirmed"])

    def test_ledger_lock_file_is_gitignored(self):
        """`eleven reserve` leaves production/audiovisual/elevenlabs-ledger.json.lock beside the ledger: never committed."""
        lines = (REPO / ".gitignore").read_text(encoding="utf-8").splitlines()
        self.assertIn("production/audiovisual/elevenlabs-ledger.json.lock", lines)

    def _settled_with_usage(self, usage=100000):
        text = _sentences(2)
        plan, d = self._write("a", [("f01s001-t01", text)])
        self.assertEqual(self._reserve(plan, d)[0], 0)
        self.assertEqual(self._settle("f01s001-t01", len(text), "gen-1", text, usage=usage)[0], 0)

    def test_monthly_credits_is_the_upgraded_plan(self):
        """2 Dec 2026: the plan is 441,650 credits a month (was 363,000): a --remaining the old constant called stale
        is the real one now."""
        self.assertEqual(eleven.MONTHLY_CREDITS, 441650)
        self._settled_with_usage(100000)
        plan2, d2 = self._write("b", [("f01s002-t01", _sentences(2, 50))], job="narration-elevenlabs-0000bbbb")
        self.assertEqual(self._reserve(plan2, d2, 441650 - 100000)[0], 0)      # 341,650: over the old 263,000
        plan3, d3 = self._write("c", [("f01s003-t01", _sentences(2, 80))], job="narration-elevenlabs-0000cccc")
        code, out = self._reserve(plan3, d3, 441650 - 100000 + 1)
        self.assertEqual(code, 2, out)
        self.assertIn("441650", out)

    def test_monthly_total_comes_from_rates(self):
        """The stale guard's total is rates.json elevenlabs_monthly_credits (no flag, no default): another plan is
        another rates file."""
        self.rates.write_text(json.dumps({"elevenlabs_monthly_credits": 450000}), encoding="utf-8")
        self._settled_with_usage(100000)
        plan2, d2 = self._write("b", [("f01s002-t01", _sentences(2, 50))], job="narration-elevenlabs-0000bbbb")
        self.assertEqual(self._reserve(plan2, d2, 450000 - 100000)[0], 0)
        plan3, d3 = self._write("c", [("f01s003-t01", _sentences(2, 80))], job="narration-elevenlabs-0000cccc")
        code, out = self._reserve(plan3, d3, 450000 - 100000 + 1)
        self.assertEqual(code, 2, out)
        self.assertIn("450000", out)
        self.assertEqual(json.loads(self.ledger.read_text(encoding="utf-8"))["batches"][-1]["monthly_credits"], 450000)

    def test_a_settle_from_an_earlier_month_does_not_block_a_fresh_remaining(self):
        """The stale guard compares with this month's usage only: after the reset the first --remaining needs no
        --reset-confirmed (and one from the current month still blocks, test_reserve_refuses_stale_remaining)."""
        self._settled_with_usage(400000)
        data = json.loads(self.ledger.read_text(encoding="utf-8"))
        for r in data["rows"]:
            if r.get("settled_at"):
                r["settled_at"] = "2026-11-30T10:00:00+00:00"
        self.ledger.write_text(json.dumps(data), encoding="utf-8")
        plan2, d2 = self._write("b", [("f01s002-t01", _sentences(2, 50))], job="narration-elevenlabs-0000bbbb")
        with mock.patch.object(eleven, "_now", return_value="2026-12-02T09:00:00+00:00"):
            code, out = self._reserve(plan2, d2, eleven.MONTHLY_CREDITS)
        self.assertEqual(code, 0, out)
        self.assertFalse(json.loads(self.ledger.read_text(encoding="utf-8"))["batches"][-1]["reset_confirmed"])
        # the same ledger read in November (the settle's own month) is stale input again
        plan3, d3 = self._write("c", [("f01s003-t01", _sentences(2, 80))], job="narration-elevenlabs-0000cccc")
        with mock.patch.object(eleven, "_now", return_value="2026-11-30T23:00:00+00:00"):
            code, out = self._reserve(plan3, d3, eleven.MONTHLY_CREDITS)
        self.assertEqual(code, 2, out)
        self.assertIn("--reset-confirmed", out)

    def test_settle_mismatch_blocks_next(self):
        text = _sentences(4)
        plan, d = self._write("a", [("f01s001-t01", text)])
        self.assertEqual(self._reserve(plan, d)[0], 0)
        code, out = self._settle("f01s001-t01", round(len(text) * 1.03), "gen-1", text)
        self.assertEqual(code, 0, out)
        self.assertIn("2%", out)
        plan2, d2 = self._write("b", [("f01s002-t01", _sentences(2, 50))], job="narration-elevenlabs-0000bbbb")
        code, out = self._reserve(plan2, d2)
        self.assertEqual(code, 2, out)
        self.assertIn("--explain", out)
        code, out = self._reserve(plan2, d2, 300000, "--explain", "the account read 3% more: tag pricing")
        self.assertEqual(code, 0, out)
        data = json.loads(self.ledger.read_text(encoding="utf-8"))
        self.assertEqual(data["batches"][0]["status"], "explained")
        code, out = run("eleven", "status", "--ledger", self.ledger)
        self.assertEqual(code, 0, out)
        self.assertIn("f01s002-t01", out)       # open take ids are listed

    def test_settle_within_2pct_does_not_block(self):
        text = _sentences(4)
        plan, d = self._write("a", [("f01s001-t01", text)])
        self.assertEqual(self._reserve(plan, d)[0], 0)
        self.assertEqual(self._settle("f01s001-t01", len(text), "gen-1", text)[0], 0)
        code, out = self._settle("f01s001-t01", len(text), "gen-2", text)
        self.assertEqual(code, 2, out)          # no open reservation left: never settled twice
        plan2, d2 = self._write("b", [("f01s002-t01", _sentences(2, 50))], job="narration-elevenlabs-0000bbbb")
        self.assertEqual(self._reserve(plan2, d2)[0], 0)


if __name__ == "__main__":
    unittest.main()


class OrderReserveTest(LedgerTest):
    """`eleven reserve --order`: the batch stays inside a narration order make wrote. Nothing is issued or generated."""

    def setUp(self):
        super().setUp()
        self.root = self.tmp / "root"
        self.root.mkdir()
        self.text = _sentences(2)

    def _order(self, plan, takes, credits=None, kind="first", redo_of=None, lang="bn"):
        from eav import narrorder
        n = credits if credits is not None else 10 ** 5
        rm = {"allowance": n, "settled": 0, "open": 0, "ledger_available": n}
        doc = narrorder.build(self.root, lang, "source", "film-01", kind, plan, takes, redo_of, rm, "ab" * 32)
        return narrorder.write(self.root, doc)

    def _first(self, *ids, **kw):
        return self._order(self.plan, [{"take_id": i, "round": 1, "reason": "first"} for i in ids], **kw)

    def _res(self, order, *extra, scripts=None):
        return self._reserve(self.plan, scripts or self.d, 300000, "--order", order, *extra)

    def _ledger_bytes(self):
        return self.ledger.read_bytes() if self.ledger.exists() else None

    def _make(self, ids=("a-t01", "a-t02"), scripts=None):
        self.plan, self.d = self._write("p", [(i, self.text) for i in ids], scripts)

    def test_reserve_with_order_stamps_rows(self):
        self._make()
        path, sha = self._first("a-t01", "a-t02")
        code, out = self._res(path)
        self.assertEqual(code, 0, out)
        rows = self._rows()
        self.assertEqual([r["order_sha256"] for r in rows], [sha, sha])
        self.assertEqual(sha, hashlib.sha256(path.read_bytes()).hexdigest())
        self.assertEqual({r["status"] for r in rows}, {"reserved"})        # nothing issued or generated
        self.assertEqual(self._res(path)[0], 0)                            # resume-safe, and not doubled
        self.assertEqual(len(self._rows()), 2)

    def test_reserve_without_order_unchanged(self):
        self._make()
        code, out = self._reserve(self.plan, self.d)
        self.assertEqual(code, 0, out)
        self.assertTrue(all("order_sha256" not in r for r in self._rows()))
        before = self._ledger_bytes()
        plan, d = self._write("q", [("a-t01", self.text)], {"a-t01": self.text.replace("এখানে", "ওখানে", 1)})
        code, out = self._reserve(plan, d)
        self.assertEqual(code, 2, out)
        self.assertEqual(self._ledger_bytes(), before)

    def test_reserve_refuses_over_order_credits(self):
        tagged = {i: "[warmly] " + self.text for i in ("a-t01", "a-t02")}
        self._make(scripts=tagged)
        need = 2 * len("[warmly] " + self.text)
        path, sha = self._first("a-t01", "a-t02", credits=2 * len(self.text))     # the untagged room fits; the tags do not
        code, out = self._res(path)
        self.assertEqual(code, 2, out)
        self.assertIn("order-001.json", out)
        self.assertIn(f"{need}", out)
        self.assertFalse(self.ledger.exists())                                    # byte-identical: no ledger at all
        self.assertEqual(self._reserve(self.plan, self.d, 300000)[0], 0)           # the same scripts without an order go through
        before = self._ledger_bytes()
        self.ledger.unlink()
        path1, _ = self._first("a-t01", "a-t02", credits=need - 1)
        code, out = self._res(path1)
        self.assertEqual(code, 2, out)
        self.assertFalse(self.ledger.exists())
        path2, _ = self._first("a-t01", "a-t02", credits=need)                    # exactly the room is allowed
        self.assertEqual(self._res(path2)[0], 0)
        self.assertEqual(sum(r["chars"] for r in self._rows()), need)
    def test_reserve_counts_the_orders_open_rows(self):
        """Two batches of one order: the second is held to what the first left of max_credits."""
        self._make(scripts={"a-t01": "[warmly] " + self.text, "a-t02": "[warmly] " + self.text})
        t2 = self.d / "a-t02.txt"
        t2.rename(self.d / "a-t02.hold")
        one = len("[warmly] " + self.text)
        path, _ = self._first("a-t01", "a-t02", credits=2 * one - 1)
        self.assertEqual(self._res(path)[0], 0)                                    # a-t01 alone fits
        (self.d / "a-t02.hold").rename(t2)
        before = self._ledger_bytes()
        code, out = self._res(path)                                                # a-t02 would pass max_credits by one
        self.assertEqual(code, 2, out)
        self.assertIn(str(2 * one), out)
        self.assertEqual(self._ledger_bytes(), before)


    def test_reserve_refuses_take_not_in_order(self):
        self._make()
        path, _ = self._first("a-t01")
        code, out = self._res(path)
        self.assertEqual(code, 2, out)
        self.assertIn("a-t02", out)
        self.assertFalse(self.ledger.exists())

    def test_reserve_refuses_round_over_cap(self):
        text = self.text
        self.plan, self.d = self._write("p", [("a-t01", text)])
        self.assertEqual(self._reserve(self.plan, self.d)[0], 0)
        self.assertEqual(self._settle("a-t01", len(text), "gen-1", text)[0], 0)
        for n, job in ((2, "bb"), (3, "cc")):
            self.plan, self.d = self._write(f"r{n}", [("a-t01", text)], job=f"narration-elevenlabs-{job}")
            path, _ = self._order(self.plan, [{"take_id": "a-t01", "round": n, "reason": "auto:words"}], kind="redo", redo_of="j1")
            code, out = self._res(path)                                    # no --redo: the order's reason applies
            self.assertEqual(code, 0, out)
            self.assertEqual(self._rows()[-1]["reason"], "redo:auto:words")
            self.assertEqual(self._rows()[-1]["round"], n)
            self.assertEqual(self._settle("a-t01", len(text), f"gen-{n}", text)[0], 0)
        # a fourth take: the order cannot name it (build refuses), and a hand-forged one fails the recorded sha
        with self.assertRaisesRegex(ValueError, "MAX_ROUND"):
            self._order(self.plan, [{"take_id": "a-t01", "round": 4, "reason": "auto:words"}], kind="redo", redo_of="j1")
        self.plan, self.d = self._write("r4", [("a-t01", text)], job="narration-elevenlabs-dd")
        path, _ = self._order(self.plan, [{"take_id": "a-t01", "round": 3, "reason": "auto:words"}], kind="redo", redo_of="j1")
        before = self._ledger_bytes()
        code, out = self._res(path)                                        # the order says round 3; the ledger says round 4
        self.assertEqual(code, 2, out)
        self.assertIn("round 4", out)
        self.assertEqual(self._ledger_bytes(), before)
        doc = json.loads(path.read_text(encoding="utf-8"))
        doc["takes"][0]["round"] = 4
        path.write_text(json.dumps(doc), encoding="utf-8")
        code, out = self._res(path)
        self.assertEqual(code, 2, out)
        self.assertEqual(self._ledger_bytes(), before)

    def test_reserve_refuses_round_the_order_does_not_name(self):
        text = self.text
        self.plan, self.d = self._write("p", [("a-t01", text)])
        self.assertEqual(self._reserve(self.plan, self.d)[0], 0)
        self.assertEqual(self._settle("a-t01", len(text), "gen-1", text)[0], 0)
        self.plan, self.d = self._write("r2", [("a-t01", text)], job="narration-elevenlabs-bb")
        path, _ = self._order(self.plan, [{"take_id": "a-t01", "round": 3, "reason": "auto:words"}], kind="redo", redo_of="j1")
        before = self._ledger_bytes()
        code, out = self._res(path)
        self.assertEqual(code, 2, out)
        self.assertIn("round 2", out)
        self.assertEqual(self._ledger_bytes(), before)

    def test_reserve_refuses_stale_plan_sha(self):
        self._make()
        path, _ = self._first("a-t01", "a-t02")
        plan = json.loads(self.plan.read_text(encoding="utf-8"))
        plan["takes"][0]["text"] += " "                       # any change to the plan after the order
        self.plan.write_text(json.dumps(plan, ensure_ascii=False), encoding="utf-8")
        code, out = self._res(path)
        self.assertEqual(code, 2, out)
        self.assertIn("plan", out)
        self.assertFalse(self.ledger.exists())

    def test_reserve_refuses_other_title_edition_draft_or_language(self):
        self._make()
        for k, v in (("title_slug", "other"), ("edition_id", "ed-other"), ("job_draft", "narration-elevenlabs-9999"),
                     ("language", "en")):
            plan, d = self._write(f"x-{k}", [("a-t01", self.text), ("a-t02", self.text)])
            path, _ = self._order(plan, [{"take_id": i, "round": 1, "reason": "first"} for i in ("a-t01", "a-t02")])
            doc = json.loads(plan.read_text(encoding="utf-8"))
            doc[k] = v
            plan.write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
            # the plan changed, so its sha is stale too: re-make the order from the changed plan's old identity instead
            data = json.loads(path.read_text(encoding="utf-8"))
            data["takes_plan"]["sha256"] = hashlib.sha256(plan.read_bytes()).hexdigest()
            path.write_text(json.dumps(data), encoding="utf-8")
            from eav import narrorder
            path.with_suffix(".sha256").write_text(narrorder.sha256_bytes(path.read_bytes()) + "\n")
            code, out = self._reserve(plan, d, 300000, "--order", path)
            self.assertEqual(code, 2, (k, out))
            self.assertIn(k if k != "language" else "language", out)
            self.assertFalse(self.ledger.exists())

    def test_reserve_refuses_an_order_make_did_not_record(self):
        self._make()
        path, _ = self._first("a-t01", "a-t02")
        path.with_suffix(".sha256").unlink()
        code, out = self._res(path)
        self.assertEqual(code, 2, out)
        self.assertIn("recorded", out)
        path, _ = self._first("a-t01", "a-t02")
        data = json.loads(path.read_text(encoding="utf-8"))
        data["max_credits"] += 1
        path.write_text(json.dumps(data), encoding="utf-8")
        code, out = self._res(path)
        self.assertEqual(code, 2, out)
        self.assertFalse(self.ledger.exists())

    def test_reserve_refuses_a_redo_that_differs_from_the_order(self):
        text = self.text
        self.plan, self.d = self._write("p", [("a-t01", text)])
        self.assertEqual(self._reserve(self.plan, self.d)[0], 0)
        self.assertEqual(self._settle("a-t01", len(text), "gen-1", text)[0], 0)
        self.plan, self.d = self._write("r2", [("a-t01", text)], job="narration-elevenlabs-bb")
        path, _ = self._order(self.plan, [{"take_id": "a-t01", "round": 2, "reason": "auto:words"}], kind="redo", redo_of="j1")
        before = self._ledger_bytes()
        for redo in ("a-t01=owner:brighter", "a-t01=auto:score-dropout"):
            code, out = self._res(path, "--redo", redo)
            self.assertEqual(code, 2, out)
            self.assertIn("differs", out)
            self.assertEqual(self._ledger_bytes(), before)
        self.assertEqual(self._res(path, "--redo", "a-t01=auto:words")[0], 0)   # the order's own reason is accepted

    def test_reserve_refuses_a_row_reserved_outside_the_order(self):
        self._make()
        self.assertEqual(self._reserve(self.plan, self.d)[0], 0)               # reserved without an order
        path, _ = self._first("a-t01", "a-t02")
        before = self._ledger_bytes()
        code, out = self._res(path)
        self.assertEqual(code, 2, out)
        self.assertIn("outside this order", out)
        self.assertEqual(self._ledger_bytes(), before)
