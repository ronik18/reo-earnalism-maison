"""Narration quality score (eav.quality, eav score): signal-level 0-100 per title, measured as the
mix plays each line; the gate (>= 80) on film, bundle-audio and preview of an expressive title."""
import argparse
import json
import tempfile
import types
import unittest
import wave
from pathlib import Path
from unittest import mock

import numpy as np

from eav import cli, quality
from eav.record import Record
from tests import test_expressive
from tests.test_cli import run

R = quality.SR
CPS = 12.0  # characters per second of the synthetic voice


def tone(s, amp=0.1, f=220.0):
    t = np.arange(int(round(R * s))) / R
    x = amp * np.sin(2 * np.pi * f * t)
    k = int(R * 0.01)  # 10 ms fades: no click, no abrupt end
    x[:k] *= np.linspace(0, 1, k)
    x[-k:] *= np.linspace(1, 0, k)
    return x.astype("float32")


def quiet(s):
    return np.full(int(round(R * s)), 1e-4, dtype="float32")


def take(speech_s, amp=0.1, lead=0.2, tail=0.3):
    return np.concatenate([quiet(lead), tone(speech_s, amp), quiet(tail)])


def write(path, x):
    pcm = (np.clip(x, -1, 1) * 32767).astype("<i2")
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(R)
        w.writeframes(pcm.tobytes())


class ScoreTests(unittest.TestCase):
    N = 20

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.d = Path(tmp.name)

    def job(self, special=None):
        """N single-voice lines of 48-67 characters at CPS; special: index -> (chars, samples)."""
        units = []
        for i in range(self.N):
            chars = 48 + i
            x = take(chars / CPS)
            if special and i in special:
                chars, x = special[i]
            k = f"s01-{i + 1:03d}"
            units.append({"unit_key": k, "text": "ক" * chars})
            write(self.d / f"{k}.wav", x)
        return units

    def flagged(self, res):
        return {f["unit_key"]: f for f in res["flagged"]}

    def test_weights_sum_to_100_and_constants(self):
        self.assertEqual(sum(quality.WEIGHTS.values()), 100)
        self.assertEqual(quality.QUALITY_MIN, 80.0)
        self.assertEqual(quality.MAX_REDO_ROUNDS, 3)
        self.assertEqual(set(quality.REDO_CATEGORIES), {"truncation", "pacing", "dropout", "abrupt_end"})

    def test_clean_job_scores_100_in_both_modes(self):
        units = self.job()
        for expressive in (True, False):
            with self.subTest(expressive=expressive):
                res = quality.score_narration(units, self.d, {}, expressive)
                self.assertEqual(res["schema"], "eav.quality/1")
                self.assertEqual(res["score"], 100.0, res["flagged"])
                self.assertEqual(res["categories"], {c: float(w) for c, w in quality.WEIGHTS.items()})
                self.assertEqual(res["lines"], self.N)
                self.assertEqual(res["flagged"], [])
                self.assertAlmostEqual(res["voice_medians"]["default"]["rate"], CPS, delta=0.6)

    def test_truncated_and_stalled_lines_are_redo(self):
        units = self.job({3: (120, take(4.0)),  # 120 characters in 4 s: words lost
                          7: (30, take(6.0)),   # 30 characters over 6 s: dragging / extra sound
                          11: (60, np.concatenate([quiet(0.2), tone(2.5), quiet(3.0), tone(2.5),
                                                   quiet(0.3)]))})  # a 3 s stall inside the line
        res = quality.score_narration(units, self.d, {}, False)
        f = self.flagged(res)
        self.assertEqual(f["s01-004"]["action"], "redo")
        self.assertEqual(f["s01-004"]["flags"][0]["category"], "truncation")
        self.assertIn("words likely missing", f["s01-004"]["flags"][0]["detail"])
        self.assertEqual(f["s01-008"]["action"], "redo")
        self.assertIn("dragging", f["s01-008"]["flags"][0]["detail"])
        self.assertEqual(f["s01-012"]["action"], "redo")
        self.assertIn("dropout", [x["category"] for x in f["s01-012"]["flags"]])
        # one line in 20 (5%) is past the 4% that costs a category all of its weight
        self.assertEqual(res["categories"]["truncation"], 0.0)
        self.assertEqual(res["categories"]["pacing"], 0.0)
        self.assertEqual(res["categories"]["dropout"], 0.0)
        self.assertLess(res["score"], quality.QUALITY_MIN)
        self.assertEqual(quality.redo_keys(res), ["s01-004", "s01-008", "s01-012"])
        # as the expressive mix plays it, the stall is shortened (tidy) but the dragging line stays
        ex = self.flagged(quality.score_narration(units, self.d, {}, True))
        self.assertNotIn("s01-012", ex)
        self.assertEqual(ex["s01-008"]["action"], "redo")
        self.assertEqual(ex["s01-004"]["action"], "redo")

    def test_missing_or_silent_take_is_truncation(self):
        units = self.job({2: (50, quiet(3.0))})
        (self.d / "s01-006.wav").unlink()
        f = self.flagged(quality.score_narration(units, self.d, {}, True))
        self.assertEqual(f["s01-003"]["flags"], [{"category": "truncation", "detail": "no speech"}])
        self.assertEqual(f["s01-006"]["action"], "redo")

    def test_abrupt_end_is_redo_and_edges_listen(self):
        cut = np.concatenate([quiet(0.2), (0.1 * np.sin(2 * np.pi * 220 * np.arange(R * 5) / R)).astype("float32")])
        units = self.job({4: (60, cut), 9: (57, take(57 / CPS, lead=1.5, tail=2.5))})
        f = self.flagged(quality.score_narration(units, self.d, {}, False))
        self.assertEqual([x["category"] for x in f["s01-005"]["flags"]], ["abrupt_end"])
        self.assertEqual(f["s01-005"]["action"], "redo")
        self.assertEqual([x["category"] for x in f["s01-010"]["flags"]], ["edges"])
        self.assertEqual(f["s01-010"]["action"], "listen")
        # the expressive mix cuts the padding (tidy): the edges are no longer heard
        self.assertNotIn("s01-010", self.flagged(quality.score_narration(units, self.d, {}, True)))

    def test_hot_segment_is_levelled_by_the_expressive_mix_but_flagged_raw(self):
        # a joined unit: the narrator's 2.0 s at the story level, 220 ms, then a 3.0 s character
        # segment ~19 dB hotter (Riya against Aditi)
        joined = np.concatenate([tone(1.8), quiet(0.2), quiet(0.22), tone(2.8, amp=0.9), quiet(0.2)])
        units = self.job({5: (54, joined)})
        k = "s01-006"
        voices = {u["unit_key"]: {"voice": "Aditi"} for u in units}
        voices[k] = {"voice": "Aditi", "segments": [{"voice": "Aditi"}, {"voice": "Riya"}],
                     "segment_seconds": [2.0, 3.0], "segment_gaps_ms": [220]}
        raw = self.flagged(quality.score_narration(units, self.d, voices, False))
        self.assertIn("level", [x["category"] for x in raw[k]["flags"]])
        self.assertEqual(raw[k]["action"], "listen")  # the mix handles level
        ex = quality.score_narration(units, self.d, voices, True)
        self.assertNotIn(k, self.flagged(ex))
        self.assertEqual(ex["categories"]["level"], 15.0)
        # a hot single-voice line too
        units = self.job({8: (56, take(56 / CPS, amp=0.9))})
        self.assertIn("s01-009", self.flagged(quality.score_narration(units, self.d, {}, False)))
        self.assertNotIn("s01-009", self.flagged(quality.score_narration(units, self.d, {}, True)))

    def test_redo_history_caps_and_pending(self):
        units = self.job({1: (120, take(4.0)), 2: (121, take(4.0)), 3: (122, take(4.0))})
        res = quality.score_narration(units, self.d, {}, True)
        quality.apply_redo_history(res, {"s01-002": 3, "s01-003": 1}, {"s01-003": "narration-x-u2"})
        f = self.flagged(res)
        self.assertEqual(f["s01-002"]["action"], "listen")
        self.assertEqual(f["s01-002"]["reason"], "redone 3 times")
        self.assertEqual(f["s01-003"]["action"], "redo")
        self.assertEqual(f["s01-003"]["pending_redo"], "narration-x-u2")
        self.assertEqual(f["s01-004"]["action"], "redo")
        self.assertEqual(quality.redo_keys(res), ["s01-004"])
        # idempotent: the history of now (the pending job ended, no rounds) gives the base actions back
        quality.apply_redo_history(res, {}, {})
        self.assertEqual(quality.redo_keys(res), ["s01-002", "s01-003", "s01-004"])

    def test_redo_commands_one_per_chunk(self):
        root = self.d / "title"
        for c, keys in (("g-c1of2", ["a-001", "a-002"]), ("g-c2of2", ["b-001"])):
            (root / "narration" / c).mkdir(parents=True)
            for k in keys:
                (root / "narration" / c / f"{k}.wav").write_bytes(b"")
        rec = types.SimpleNamespace(root=root)
        job = {"job_id": "g", "chunks": [{"job_id": "g-c1of2"}, {"job_id": "g-c2of2"}]}
        res = {"flagged": [{"unit_key": k, "action": "redo"} for k in ("a-001", "b-001", "a-002")]
               + [{"unit_key": "a-003", "action": "listen"}]}
        self.assertEqual(cli._redo_specs(rec, job, res),
                         [("g-c1of2", ["a-001", "a-002"]), ("g-c2of2", ["b-001"])])
        cmds = cli._redo_commands(rec, job, res)
        self.assertEqual(len(cmds), 2)
        self.assertTrue(cmds[0].endswith("--redo-units g-c1of2:a-001,a-002"))
        self.assertTrue(cmds[1].endswith("--redo-units g-c2of2:b-001"))

    # ---------------------------------------------------------------- the engine-aware limits (ElevenLabs plan Task 3)
    def eleven(self, units, **kw):
        return self.flagged(quality.score_narration(units, self.d, {}, False, engine="elevenlabs", **kw))

    @staticmethod
    def with_gap(gap_s, speech_s=2.0, lead=0.2, tail=0.3):
        """Speech, a silence of gap_s inside the line, speech: (chars at CPS, samples)."""
        x = np.concatenate([quiet(lead), tone(speech_s), quiet(gap_s), tone(speech_s), quiet(tail)])
        return int((2 * speech_s + gap_s) * CPS), x

    def test_engine_limits_table(self):
        L = quality.ENGINE_LIMITS
        self.assertEqual(L["parler"], {"truncation_cap_s": quality.TRUNCATION_CAP_S, "dropout_s": quality.DROPOUT_S,
                                       "dropout_tagged_s": quality.DROPOUT_S, "lead_s": quality.LEAD_S,
                                       "trail_s": quality.TRAIL_S})
        self.assertEqual((quality.TRUNCATION_CAP_S, quality.DROPOUT_S, quality.LEAD_S, quality.TRAIL_S),
                         (29.0, 1.6, 0.8, 1.5))
        self.assertEqual(L["elevenlabs"], {"truncation_cap_s": None, "dropout_s": 2.5, "dropout_tagged_s": 4.0,
                                           "lead_s": 1.2, "trail_s": 2.0})
        self.assertEqual(quality.QUALITY_MIN, 80.0)
        with self.assertRaises(ValueError):
            quality.score_narration([], self.d, {}, False, engine="nope")

    def test_eleven_long_line_not_truncation(self):
        chars = int(37.6 * CPS)
        units = self.job({5: (chars, take(37.6))})   # a 37.6 s line: past Parler's ~30 s cut-off
        parler = self.flagged(quality.score_narration(units, self.d, {}, False))
        self.assertIn("at Parler's ~30 s cut-off", parler["s01-006"]["flags"][0]["detail"])
        res = quality.score_narration(units, self.d, {}, False, engine="elevenlabs")
        self.assertEqual(res["flagged"], [])
        self.assertEqual(res["score"], 100.0)

    def test_eleven_tagged_long_pause_ok(self):
        units = self.job({6: self.with_gap(3.0), 8: self.with_gap(4.5)})
        self.assertIn("dropout", [x["category"] for x in self.flagged(
            quality.score_narration(units, self.d, {}, False))["s01-007"]["flags"]])   # Parler: any 1.6 s+ stall
        f = self.eleven(units, pause_units={"s01-007", "s01-009"})
        self.assertNotIn("s01-007", f)   # 3 s at a tagged pause: under 4.0
        self.assertEqual([x["category"] for x in f["s01-009"]["flags"]], ["dropout"])   # 4.5 s: over 4.0 anywhere
        self.assertIn("4.0", f["s01-009"]["flags"][0]["detail"])

    def test_eleven_untagged_3s_silence_flagged(self):
        units = self.job({6: self.with_gap(3.0), 8: self.with_gap(2.0)})
        f = self.eleven(units)
        self.assertEqual([x["category"] for x in f["s01-007"]["flags"]], ["dropout"])
        self.assertEqual(f["s01-007"]["action"], "redo")
        self.assertIn("2.5", f["s01-007"]["flags"][0]["detail"])
        self.assertNotIn("s01-009", f)   # 2.0 s: under 2.5 (Parler would flag it)
        self.assertIn("s01-009", self.flagged(quality.score_narration(units, self.d, {}, False)))

    def test_eleven_edges(self):
        units = self.job({4: (60, take(60 / CPS, lead=1.0, tail=1.8)), 9: (57, take(57 / CPS, lead=1.4, tail=0.3)),
                          12: (58, take(58 / CPS, lead=0.2, tail=2.4))})
        f = self.eleven(units)
        self.assertNotIn("s01-005", f)   # lead 1.0 and trail 1.8: inside 1.2 / 2.0 (Parler: edges)
        self.assertIn("s01-005", self.flagged(quality.score_narration(units, self.d, {}, False)))
        self.assertEqual([x["category"] for x in f["s01-010"]["flags"]], ["edges"])
        self.assertEqual([x["category"] for x in f["s01-013"]["flags"]], ["edges"])
        self.assertEqual(f["s01-013"]["action"], "listen")

    def test_eleven_keeps_every_other_check(self):
        cut = np.concatenate([quiet(0.2), (0.1 * np.sin(2 * np.pi * 220 * np.arange(R * 5) / R)).astype("float32")])
        units = self.job({3: (120, take(4.0)), 4: (60, cut), 5: (50, quiet(3.0))})
        f = self.eleven(units)
        self.assertIn("words likely missing", f["s01-004"]["flags"][0]["detail"])
        self.assertEqual([x["category"] for x in f["s01-005"]["flags"]], ["abrupt_end"])
        self.assertEqual(f["s01-006"]["flags"], [{"category": "truncation", "detail": "no speech"}])

    def test_parler_is_the_default_engine_and_unchanged(self):
        units = self.job({3: (120, take(4.0)), 11: (60, np.concatenate(
            [quiet(0.2), tone(2.5), quiet(3.0), tone(2.5), quiet(0.3)]))})
        for expressive in (False, True):
            self.assertEqual(quality.score_narration(units, self.d, {}, expressive),
                             quality.score_narration(units, self.d, {}, expressive, engine="parler"))


def low_result(keys, score=62.5, action_keys=None):
    """A score below the gate with truncation on action_keys (default: the first two keys)."""
    action_keys = keys[:2] if action_keys is None else action_keys
    return {"schema": quality.SCHEMA, "score": score,
            "categories": {c: float(w) for c, w in quality.WEIGHTS.items()},
            "flagged_per_category": {}, "lines": len(keys), "minutes": 0.5, "expressive": True,
            "quality_min": quality.QUALITY_MIN, "voice_medians": {},
            "flagged": [{"unit_key": k, "voice": "Arnav", "chars": 50, "rate": 30.0,
                         "flags": [{"category": "truncation", "detail": "words likely missing"}],
                         "action": "redo"} for k in action_keys]}


class GateTests(unittest.TestCase):
    """The CLI loop on an expressive title: import scores it, score --redo builds redo jobs, the gate
    refuses a missing, stale or low score and takes --accept-score with the exact score."""
    setUp = test_expressive.ExpressiveJobTests.setUp
    init_and_plan = test_expressive.ExpressiveJobTests.init_and_plan
    cast_doc = test_expressive.ExpressiveJobTests.cast_doc
    write_cast = test_expressive.ExpressiveJobTests.write_cast
    job_json = test_expressive.ExpressiveJobTests.job_json
    build = test_expressive.ExpressiveJobTests.build

    def fake_outputs(self, job_id):
        """test_expressive's fake Colab outputs; rows of a cast without tone carry no
        segment_gaps_ms (their joins use the fixed 150 ms gap), so they get it for the fake."""
        rows = self.job_json(job_id)["units"]
        if all(u.get("segment_gaps_ms") or not u.get("segments") for u in rows):
            return test_expressive.ExpressiveJobTests.fake_outputs(self, job_id)
        real = self.job_json
        self.job_json = lambda j: {**real(j), "units": [
            dict(u, segment_gaps_ms=[150] * (len(u["segments"]) - 1)) if u.get("segments") else u
            for u in real(j)["units"]]}
        try:
            return test_expressive.ExpressiveJobTests.fake_outputs(self, job_id)
        finally:
            del self.job_json

    def imported(self, doc=None, score_on_import=True):
        units, doc, job, _ = self.build(doc)
        folder = self.fake_outputs("narration-x1")
        if score_on_import:
            code, out = run("import", "narration-x1", "--root", self.root, "--from", folder, "--units", 0.5)
        else:
            with mock.patch.object(cli, "_import_quality"):
                code, out = run("import", "narration-x1", "--root", self.root, "--from", folder,
                                "--units", 0.5)
        self.assertEqual(code, 0, out)
        return [u["unit_key"] for u in job["units"]], out

    def gate(self, accept=None):
        rec = Record.load(self.root)
        job = cli._find(rec, "narration-x1")
        return cli._quality_gate(rec, job, argparse.Namespace(accept_score=accept), "film film-01")

    def events(self, result):
        return [e["detail"] for e in Record.load(self.root).data["events"]
                if e["stage"] == "quality" and e["result"] == result]

    def test_import_scores_and_the_gate_passes_a_current_score(self):
        keys, out = self.imported()
        self.assertIn("Score (advisory; the import stands", out)
        self.assertIn("quality ", out)
        ev = self.events("scored")
        self.assertEqual(len(ev), 1)
        d = ev[0]
        self.assertEqual(d["job_id"], "narration-x1")
        self.assertTrue(d["expressive"])
        self.assertEqual(sum(quality.WEIGHTS.values()), 100)
        doc = json.loads((self.root / d["path"]).read_text())
        self.assertEqual(doc["schema"], "eav.quality/1")
        self.assertEqual(set(doc["takes_sha256"]), set(keys))
        self.assertTrue(d["passed"])  # the fake takes end on a sine (abrupt_end only): 90.0
        self.assertEqual(d["score"], 90.0)
        self.assertEqual(self.gate(), {"score": 90.0, "takes_set_sha256": d["takes_set_sha256"],
                                       "accepted": False})
        with self.assertRaises(cli.Stop):  # nothing to override on a passing score
            self.gate(accept=90.0)
        code, out = run("status", "--root", self.root)
        self.assertIn("quality narration-x1 film-01: ", out)

    def test_gate_refuses_missing_then_stale_score(self):
        self.imported(score_on_import=False)
        with self.assertRaises(cli.Stop) as e:
            self.gate()
        self.assertIn("no quality score", str(e.exception))
        self.assertIn("score narration-x1", e.exception.next_action)
        self.assertIn("--redo", e.exception.next_action)
        self.assertIn(f"score narration-x1 --root {self.root}", cli.next_action(self.root))
        code, out = run("score", "narration-x1", "--root", self.root)
        self.assertEqual(code, 0, out)
        self.assertIn("categories: truncation", out)
        self.assertTrue(self.gate()["score"] >= quality.QUALITY_MIN)
        # a take changed on disk since the score: stale
        wav = self.root / "narration" / "narration-x1" / sorted(
            p.name for p in (self.root / "narration" / "narration-x1").glob("*.wav"))[0]
        wav.write_bytes(wav.read_bytes()[:-200] + b"\0" * 200)
        with self.assertRaises(cli.Stop) as e:
            self.gate()
        self.assertIn("other takes than the current ones", str(e.exception))

    def test_low_score_redo_loop_and_accept_score(self):
        keys, _ = self.imported(score_on_import=False)
        with mock.patch.object(quality, "score_narration", side_effect=lambda *a, **k: low_result(keys)):
            code, out = run("score", "narration-x1", "--root", self.root)
        self.assertEqual(code, 0, out)
        self.assertIn("below 80: 2 line(s) to redo", out)
        self.assertIn(f"--redo-units narration-x1:{keys[0]},{keys[1]}", out.split("Next:")[-1])
        with self.assertRaises(cli.Stop) as e:
            self.gate()
        self.assertEqual(e.exception.code, 5)
        self.assertIn("62.5/100 is below 80", str(e.exception))
        self.assertIn("--redo", e.exception.next_action)
        with self.assertRaises(cli.Stop):
            self.gate(accept=62.4)  # not the exact current score
        # score --redo builds one redo job for the chunk, with both keys
        with mock.patch.object(quality, "score_narration", side_effect=lambda *a, **k: low_result(keys)):
            code, out = run("score", "narration-x1", "--root", self.root, "--rates", self.rates, "--redo")
        self.assertEqual(code, 0, out)
        self.assertIn("Built narration redo job narration-x1-u1", out)
        redo = [j for j in cli._jobs(Record.load(self.root)) if j["redo"]]
        self.assertEqual([(j["job_id"], j["redo"]["unit_keys"]) for j in redo],
                         [("narration-x1-u1", keys[:2])])
        # again: the units are in a pending redo job, never built twice
        with mock.patch.object(quality, "score_narration", side_effect=lambda *a, **k: low_result(keys)):
            code, out = run("score", "narration-x1", "--root", self.root, "--rates", self.rates, "--redo")
        self.assertEqual(code, 0, out)
        self.assertIn("pending", out)
        self.assertNotIn("Built narration redo job", out)
        self.assertEqual(len([j for j in cli._jobs(Record.load(self.root)) if j["redo"]]), 1)
        # the owner's override names the exact current score; it is recorded
        info = self.gate(accept=62.5)
        self.assertTrue(info["accepted"])
        self.assertEqual(self.events("accepted")[-1]["score"], 62.5)

    def test_cap_moves_a_unit_to_listen(self):
        keys, _ = self.imported(score_on_import=False)
        rec = Record.load(self.root)
        for i in range(quality.MAX_REDO_ROUNDS):
            rec.event("narration", "unit_redo_suspect", {"source_job_id": "narration-x1",
                                                         "unit_key": keys[0], "job_id": f"narration-x1-u{i + 1}"})
        with mock.patch.object(quality, "score_narration", side_effect=lambda *a, **k: low_result(keys)):
            code, out = run("score", "narration-x1", "--root", self.root, "--rates", self.rates, "--redo")
        self.assertEqual(code, 0, out)
        doc = json.loads((self.root / "quality" / "narration-x1.json").read_text())
        f = {x["unit_key"]: x for x in doc["flagged"]}
        self.assertEqual(f[keys[0]]["action"], "listen")
        self.assertEqual(f[keys[0]]["reason"], "redone 3 times")
        redo = [j for j in cli._jobs(Record.load(self.root)) if j["redo"]]
        self.assertEqual([j["redo"]["unit_keys"] for j in redo], [[keys[1]]])

    def test_listen_only_low_score_names_accept_score_on_the_film_step(self):
        keys, _ = self.imported(score_on_import=False)
        res = low_result(keys, score=71.0, action_keys=[])
        res["flagged"] = [{"unit_key": keys[0], "voice": "Arnav", "chars": 50, "rate": 12.0,
                           "flags": [{"category": "level", "detail": "+9 dB"}], "action": "listen"}]
        with mock.patch.object(quality, "score_narration", side_effect=lambda *a, **k: json.loads(json.dumps(res))):
            self.assertEqual(run("score", "narration-x1", "--root", self.root)[0], 0)
        nxt = cli.next_action(self.root)
        self.assertNotIn("--accept-score", nxt)  # stills come first
        with mock.patch.object(cli, "_stills_view", return_value=({"k": {}}, [])), \
                mock.patch.object(cli, "_tampered", return_value=""):
            nxt = cli.next_action(self.root)
        self.assertIn("film --root", nxt)
        self.assertIn("--accept-score 71.0", nxt)

    def low(self):
        keys, _ = self.imported(score_on_import=False)
        with mock.patch.object(quality, "score_narration", side_effect=lambda *a, **k: low_result(keys)):
            self.assertEqual(run("score", "narration-x1", "--root", self.root)[0], 0)

    def state(self):
        rec = Record.load(self.root)
        return rec, cli._quality_state(rec, cli._find(rec, "narration-x1"))

    def test_planted_quality_accepted_event_is_ignored(self):
        """Only an event the owner's --accept-score command wrote counts: no command or by, another by, an unknown
        command, or a non-dict detail never accept a score."""
        self.low()
        rec, st = self.state()
        self.assertFalse(st["accepted"])
        base = {"job_id": "narration-x1", "score": st["score"], "takes_set_sha256": st["digest"]}
        for extra in ({}, {"command": "film film-01"}, {"by": cli.QUALITY_ACCEPT_BY},
                      {"command": "film film-01", "by": "owner"},
                      {"command": "film film-01", "by": "make"},
                      {"command": "score", "by": cli.QUALITY_ACCEPT_BY},
                      {"command": "film film-01 --x", "by": cli.QUALITY_ACCEPT_BY},
                      {"command": None, "by": None}, {"command": 7, "by": cli.QUALITY_ACCEPT_BY}):
            rec.event("quality", "accepted", {**base, **extra})
            rec, st = self.state()
            self.assertFalse(st["accepted"], extra)

    def test_real_accept_score_event_still_counts(self):
        """Each command that writes the event through cli._quality_gate still counts, and records the by it checks."""
        for command in ("film film-01", "bundle-audio", "preview", "bundle-audio --narration-only",
                        "bundle-audio --narration-only --review"):
            with self.subTest(command=command):
                self.setUp()
                self.low()
                rec = Record.load(self.root)
                job = cli._find(rec, "narration-x1")
                self.assertFalse(cli._quality_state(rec, job)["accepted"])
                cli._quality_gate(rec, job, argparse.Namespace(accept_score=62.5), command)
                rec, st = self.state()
                self.assertTrue(st["accepted"])
                ev = [e for e in rec.data["events"] if (e["stage"], e["result"]) == ("quality", "accepted")][-1]
                self.assertEqual((ev["detail"]["command"], ev["detail"]["by"]), (command, cli.QUALITY_ACCEPT_BY))

    def test_title_without_the_expressive_layer_is_never_gated(self):
        units = self.init_and_plan()
        self.write_cast(self.cast_doc(units, tone=False))
        code, out = run("job", "narration", "--root", self.root, "--rates", self.rates,
                        "--job-id", "narration-x1")
        self.assertEqual(code, 0, out)
        folder = self.fake_outputs("narration-x1")
        code, out = run("import", "narration-x1", "--root", self.root, "--from", folder, "--units", 0.5)
        self.assertEqual(code, 0, out)
        self.assertNotIn("Score (advisory", out)
        self.assertEqual(self.events("scored"), [])
        self.assertIsNone(self.gate())
        self.assertNotIn("score narration-x1", cli.next_action(self.root))


if __name__ == "__main__":
    unittest.main()
