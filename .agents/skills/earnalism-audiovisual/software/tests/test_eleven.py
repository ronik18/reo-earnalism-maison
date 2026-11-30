"""split-takes (one take per same-voice run) and the ElevenLabs credit ledger (reserve/settle).

ElevenLabs plan Task 1 (docs/superpowers/plans/2026-11-30-elevenlabs-narration.md; design §5.2, §6, §7).
No network, no credits: the ledger is a local JSON file and the takes are text files."""
import contextlib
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
    "bn": {"narrator": {"voice_id": SUBHAJIT, "voice_name": "Subhajit – Grounded Bengali Storyteller", "settings": {}},
           "male": [{"voice_id": "MaleOneVoiceId00001", "voice_name": "Male one", "settings": {}},
                    {"voice_id": "MaleTwoVoiceId00002", "voice_name": "Male two", "settings": {}}],
           "female": [{"voice_id": "FemaleOneVoiceId001", "voice_name": "Female one", "settings": {}},
                      {"voice_id": "FemaleTwoVoiceId002", "voice_name": "Female two", "settings": {}}]},
    "en": {"narrator": {"voice_id": "XdbTvfQSkW1sgZYKdZdF", "voice_name": "Sakshi – Warm Bedtime Storyteller",
                        "settings": {"speed": 1.08}}, "male": [], "female": []}}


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
                         "--min-s", 20, "--max-s", 45, "--cps", 10.6, "--author", "রবীন্দ্রনাথ ঠাকুর")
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
                         "--author", "রবীন্দ্রনাথ ঠাকুর")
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
        plan = self._split()
        takes = plan["takes"]
        for i, t in enumerate(takes):
            self.assertAlmostEqual(t["est_s"], round(t["chars"] / 10.6, 1))
            if t["role"] != "narrator":
                continue
            if 20 <= t["est_s"] <= 45:
                continue
            same_run = [u for u in takes if u["scene"] == t["scene"] and u["voice"] == "narrator"]
            prev = takes[i - 1] if i and takes[i - 1]["scene"] == t["scene"] else None
            nxt = takes[i + 1] if i + 1 < len(takes) and takes[i + 1]["scene"] == t["scene"] else None
            bounded = ((prev is None or prev["voice"] != "narrator")
                       and (nxt is None or nxt["voice"] != "narrator"))
            one_sentence = len(eleven.sentences(t["text"])) == 1
            # a short take inside a longer run only where joining it to its narrator neighbour would pass 45 s
            # (thakurda f01s007: a 39.0 s sentence and a 9.2 s one, 48.2 s together)
            unjoinable = all(round(t["chars"] + n["chars"] + 1) / 10.6 > 45
                             for n in (prev, nxt) if n is not None and n["voice"] == "narrator")
            self.assertTrue((t["est_s"] < 20 and (bounded or unjoinable)) or (t["est_s"] > 45 and one_sentence),
                            (t["take_id"], t["est_s"], len(same_run)))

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
        lines = [("s1", "A", 100), ("s1", "B", 50), ("s2", "C", 10), ("s2", "D", 10), ("s3", "E", 5),
                 ("s3", "C", 5)]
        got = eleven.assign_speakers([(sc, sp, "male", n) for sc, sp, n in lines])
        self.assertEqual(got["A"], "male-1")
        self.assertEqual(got["B"], "male-2")
        self.assertNotEqual(got["C"], got["D"])
        self.assertNotEqual(got["E"], got["C"])


def _plan(takes, job="narration-elevenlabs-0000aaaa", lang="bn"):
    voice = ROSTER[lang]["narrator"]
    return {"schema": "eav.takes-plan/1", "job_draft": job, "title_slug": "t", "model": "eleven_v3",
            "language": lang, "voices": {"narrator": voice},
            "takes": [{"take_id": tid, "scene": tid.split("-")[0], "voice": "narrator", "role": "narrator",
                       "speaker": None, "spans": [], "text": text, "join_before": "" if i == 0 else " ",
                       "chars": len(text), "est_s": round(len(text) / 10.6, 1)}
                      for i, (tid, text) in enumerate(takes)],
            "frames": [], "cast_sha256": None, "cast_voices_sha256": None, "roster_sha256": "0" * 64}


def _sentences(n, start=0):
    return " ".join(f"বাক্য নম্বর {start + i:04d} এখানে শেষ।" for i in range(n))


class LedgerTest(_Tmp):
    def setUp(self):
        super().setUp()
        self.ledger = self.tmp / "elevenlabs-ledger.json"

    def _write(self, name, takes, scripts=None, **kw):
        d = self.tmp / name
        d.mkdir()
        plan = _plan(takes, **kw)
        p = d / "takes-plan.json"
        p.write_text(json.dumps(plan, ensure_ascii=False), encoding="utf-8")
        for tid, text in takes:
            (d / f"{tid}.txt").write_text((scripts or {}).get(tid, text) + "\n", encoding="utf-8")
        return p, d

    def _reserve(self, plan, scripts, remaining=300000, *extra):
        return run("eleven", "reserve", "--ledger", self.ledger, "--plan", plan, "--scripts", scripts,
                   "--remaining", remaining, *extra)

    def _settle(self, take, credits, gen):
        return run("eleven", "settle", "--ledger", self.ledger, "--take", take, "--generation-id", gen,
                   "--flow-id", "flow-1", "--session-id", "sess-1", "--credits", credits,
                   "--usage-after", 50000)

    def _rows(self):
        return json.loads(self.ledger.read_text(encoding="utf-8"))["rows"]

    def test_reserve_prints_billed_characters_and_writes_rows(self):
        text = _sentences(3)
        plan, d = self._write("a", [("f01s001-t01", text)], {"f01s001-t01": "[warmly] " + text})
        code, out = self._reserve(plan, d)
        self.assertEqual(code, 0, out)
        self.assertIn(f"{len('[warmly] ' + text)} billed characters", out)
        row, = self._rows()
        self.assertEqual((row["status"], row["round"], row["reason"]), ("reserved", 1, "first"))
        self.assertEqual(row["chars"], len("[warmly] " + text))
        self.assertRegex(row["key"], r"^[0-9a-f]{64}$")
        self.assertEqual(row["voice_id"], SUBHAJIT)
        code, out = self._reserve(plan, d)     # resume-safe: an open reservation is not doubled
        self.assertEqual(code, 0, out)
        self.assertEqual(len(self._rows()), 1)

    def test_reserve_refuses_changed_words(self):
        text = _sentences(2)
        plan, d = self._write("a", [("f01s001-t01", text)], {"f01s001-t01": text.replace("এখানে", "ওখানে", 1)})
        code, out = self._reserve(plan, d)
        self.assertEqual(code, 2, out)
        self.assertFalse(self.ledger.exists())

    def test_reserve_refuses_duplicate_key(self):
        text = _sentences(2)
        plan, d = self._write("a", [("f01s001-t01", text)])
        self.assertEqual(self._reserve(plan, d)[0], 0)
        code, out = self._settle("f01s001-t01", len(text), "gen-1")
        self.assertEqual(code, 0, out)
        code, out = self._reserve(plan, d)
        self.assertEqual(code, 2, out)
        self.assertIn("already generated", out)
        self.assertEqual(len(self._rows()), 1)
        code, out = self._reserve(plan, d, 300000, "--redo", "f01s001-t01=owner:too fast")
        self.assertEqual(code, 0, out)
        row = self._rows()[-1]
        self.assertEqual((row["round"], row["reason"]), (2, "redo:owner:too fast"))

    def test_reserve_refuses_round_4(self):
        text = _sentences(2)
        plan, d = self._write("a", [("f01s001-t01", text)])
        self.assertEqual(self._reserve(plan, d)[0], 0)
        self.assertEqual(self._settle("f01s001-t01", len(text), "gen-1")[0], 0)
        for n in (2, 3):
            code, out = self._reserve(plan, d, 300000, "--redo", "f01s001-t01=duration,tail")
            self.assertEqual(code, 0, out)
            self.assertEqual(self._settle("f01s001-t01", len(text), f"gen-{n}")[0], 0)
        code, out = self._reserve(plan, d, 300000, "--redo", "f01s001-t01=duration")
        self.assertEqual(code, 2, out)
        self.assertIn("round 4", out)
        self.assertEqual([r["round"] for r in self._rows()], [1, 2, 3])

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

    def test_settle_mismatch_blocks_next(self):
        text = _sentences(4)
        plan, d = self._write("a", [("f01s001-t01", text)])
        self.assertEqual(self._reserve(plan, d)[0], 0)
        code, out = self._settle("f01s001-t01", round(len(text) * 1.03), "gen-1")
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
        self.assertIn("open", out)

    def test_settle_within_2pct_does_not_block(self):
        text = _sentences(4)
        plan, d = self._write("a", [("f01s001-t01", text)])
        self.assertEqual(self._reserve(plan, d)[0], 0)
        self.assertEqual(self._settle("f01s001-t01", len(text), "gen-1")[0], 0)
        code, out = self._settle("f01s001-t01", len(text), "gen-1")
        self.assertEqual(code, 2, out)          # no open reservation left: never settled twice
        plan2, d2 = self._write("b", [("f01s002-t01", _sentences(2, 50))], job="narration-elevenlabs-0000bbbb")
        self.assertEqual(self._reserve(plan2, d2)[0], 0)


if __name__ == "__main__":
    unittest.main()
