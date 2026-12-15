"""import-take --manifest: the ElevenLabs take manifest v2 (several voices, a per-unit voice map, per-voice voicecheck).

ElevenLabs plan Task 2 (docs/superpowers/plans/2026-11-30-elevenlabs-narration.md; design §8, §9) with the lane
decisions root confirmed on 30 Nov 2026: gating is cast.gated only (no `expressive` key), narrator segments carry
speaker null, a redo is a new job <job>-uN through unit_replaced, import is all-or-nothing, pieces are named
<unit_key>#<segment>, voicecheck lives at takes[].voicecheck.pass, and the roster's post.atempo is applied once.

No network and no credits: the takes are generated sine/noise WAVs with real silences, the ledger a local file."""
import contextlib
import copy
import hashlib
import io
import json
import shutil
import subprocess
import tempfile
import unittest
import wave
from pathlib import Path
from unittest import mock

import numpy as np

from eav import cli, eleven, eleven_import, jobunits, voicecheck
from eav.record import Record, sha256_file

REPO = Path(__file__).resolve().parents[4]
BICHARAK = REPO / "production" / "audiovisual" / "bicharak"
V1_JOB = "narration-elevenlabs-0bca7520"
RATE = 44100
SAKSHI, MALE1 = "XdbTvfQSkW1sgZYKdZdF", "EnMaleOneVoiceId0001"
ROSTER = {
    "schema": "eav.voices/2", "engine": "elevenlabs", "model": "eleven_v3", "status": "chosen",
    "en": {"narrator": {"voice_id": SAKSHI, "voice_name": "Sakshi", "settings": {}, "cps": 10.6},
           "male": [{"voice_id": MALE1, "voice_name": "Male one", "settings": {}}], "female": []},
    "bn": {"narrator": {"voice_id": "j5PhP1QJv2DvlhRv3mEv", "voice_name": "Subhajit", "settings": {}, "cps": 10.6},
           "male": [], "female": []}}
# one sentence over voice.MAX_UNIT_CHARS (200): the default grid (cast.json, split-takes) splits it into clause units,
# the continuous style would not (review C1)
LONG = ("After the long years away with his friend the Cornish ogre, having said all that he had to say, for his "
        "conversation was limited, he determined to return to his own castle, and when he arrived he saw the "
        "children playing in the garden.")
PARAS = [("a1", "heading", "The Garden"),
         ("a2", "paragraph", "Every afternoon the children played in the garden. It was large and lovely."),
         ("a3", "paragraph", "The giant came back. He had been away for seven years. " + LONG)]
SOURCE = {"language": "en", "edition_id": "e-1", "revision_id": "r-1", "content_sha256": "c" * 64,
          "rights": {"reader": ["preview", "read"]}, "public_domain_evidence": True, "state": "live",
          "assets": [], "timing_maps": [],
          "units": [{"unit_id": "u-1", "title": "One",
                     "paragraphs": [{"anchor_id": a, "kind": k, "text": t} for a, k, t in PARAS[:2]]},
                    {"unit_id": "u-2", "title": "Two",
                     "paragraphs": [{"anchor_id": PARAS[2][0], "kind": PARAS[2][1], "text": PARAS[2][2]}]}]}
FREQ = {"narrator": 190.0, "male-1": 120.0}
CPS = 14.0   # the synthetic "speech" rate: every piece lasts len(text) / CPS seconds


def run(*argv):
    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
        code = cli.main([str(a) for a in argv])
    return code, out.getvalue()


def write_wav(path: Path, x: np.ndarray, rate=RATE):
    pcm = np.clip(np.round(x * 32767), -32768, 32767).astype("<i2")
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(pcm.tobytes())


def wav_seconds(path: Path) -> float:
    with wave.open(str(path)) as w:
        return w.getnframes() / w.getframerate()


def _floor(n, seed):
    return (np.random.default_rng(seed).standard_normal(n) * 10 ** (-58 / 20)).astype(np.float64)


def _voiced(seconds, freq, seed):
    """A breathy "voiced" tone: fundamental plus two harmonics, 20 ms fades, over a quiet noise floor."""
    n = int(round(seconds * RATE))
    t = np.arange(n) / RATE
    x = 0.22 * np.sin(2 * np.pi * freq * t) + 0.06 * np.sin(4 * np.pi * freq * t) + 0.03 * np.sin(6 * np.pi * freq * t)
    f = int(0.02 * RATE)
    ramp = np.linspace(0, 1, f)
    x[:f] *= ramp
    x[-f:] *= ramp[::-1]
    return x + _floor(n, seed)


class _Title(unittest.TestCase):
    """A two-scene English title with one character (Giant, male): f01s001-002 is narrator + character."""
    CAST_UNITS = {"f01s001-002": [{"role": "narrator", "text": "Every afternoon the children played "},
                                  {"role": "character", "speaker": "Giant", "text": "in the garden."}],
                  "f01s002-001": [{"role": "character", "speaker": "Giant", "text": "The giant came back."}]}
    ATEMPO = None

    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="eav-eleven-import-")
        self.addCleanup(tmp.cleanup)
        self.d = Path(tmp.name)
        self.root = self.d / "titles" / "selfish-giant"
        src = self.d / "selfish-giant.json"
        src.write_text(json.dumps(SOURCE), encoding="utf-8")
        self.assertEqual(run("init", "--pipeline", "legacy", src, "--root", self.root)[0], 0)
        self.assertEqual(run("plan", "--root", self.root)[0], 0)
        roster = copy.deepcopy(ROSTER)
        if self.ATEMPO is not None:
            roster["en"]["narrator"]["post"] = {"atempo": self.ATEMPO}
        self.roster = self.d / "voices-elevenlabs.json"
        self.roster.write_text(json.dumps(roster), encoding="utf-8")
        patcher = mock.patch.object(eleven, "ROSTER", self.roster)
        patcher.start()
        self.addCleanup(patcher.stop)
        rec = json.loads((self.root / "record.json").read_text(encoding="utf-8"))
        s = rec["source"]
        (self.root / "specs").mkdir()
        self.cast = {"schema": "eav.cast/1", "title": rec["title_slug"], "source_revision": s["revision_id"],
                     "source_sha256": s["content_sha256"],
                     "narrator": {"gender": "female", "rationale": "a third-person telling"},
                     "characters": {"Giant": {"gender": "male"}}, "units": self.CAST_UNITS}
        (self.root / "specs" / "cast.json").write_text(json.dumps(self.cast), encoding="utf-8")
        eleven.assign_voices(self.root)
        self.scripts, self.audio = self.d / "takes", self.d / "audio"
        self.plan = eleven.split_takes(self.root, "film-01", self.scripts, author="Oscar Wilde", closing="The end")
        self.plan_path = self.scripts / "takes-plan.json"
        self.audio.mkdir()
        self.ledger = self.d / "elevenlabs-ledger.json"
        self.used = 0
        for t in self.plan["takes"]:
            self.write_take(t)
        for f in self.plan["frames"]:
            self.write_frame(f)
        self.reserve_and_settle()

    # -------------------------------------------------------------- fixtures
    def pieces(self, t):
        plan = json.loads((self.root / "plan.json").read_text(encoding="utf-8"))
        sc = next(sc for sc in plan["plan"]["films"][0]["scenes"] if sc["scene_id"] == t["scene"])
        text, ps = eleven._pieces(sc, "en", self.CAST_UNITS)
        at = {(p["unit_key"], p["segment"]): text[p["start"]:p["end"]] for p in ps}
        return [at[(s["unit_key"], s["segment"])] for s in t["spans"]]

    def write_take(self, t, seed=0, zeros=False, freq=None):
        """<take_id>.wav: one tone per piece (len/CPS s), 0.35 s silences between, 0.12 s edges."""
        f = freq or FREQ[t["voice"]]
        parts = [_floor(int(0.12 * RATE), seed + 1)]
        for i, p in enumerate(self.pieces(t)):
            if i:
                parts.append(_floor(int(0.35 * RATE), seed + 10 + i))
            parts.append(_voiced(len(p.strip()) / CPS, f, seed + 20 + i))
        parts.append(_floor(int(0.12 * RATE), seed + 2))
        x = np.concatenate(parts)
        if zeros:   # a dropout: 0.2 s of digital zero inside the take
            k = len(x) // 2
            x[k:k + int(0.2 * RATE)] = 0.0
        write_wav(self.audio / f"{t['take_id']}.wav", x)

    def write_frame(self, f, seed=0, freq=None):
        """<frame take_id>.wav: the spoken title/author/closing, one narrator tone."""
        x = np.concatenate([_floor(int(0.12 * RATE), seed + 3),
                            _voiced(max(len(f["text"]) / CPS, 0.6), freq or FREQ["narrator"], seed + 4),
                            _floor(int(0.12 * RATE), seed + 5)])
        write_wav(self.audio / f"{f['take_id']}.wav", x)

    def reserve_and_settle(self, redo=None):
        scripts = self.scripts
        if redo:   # only the redone takes' scripts go to reserve (the rest are generated already)
            scripts = self.d / "redo-scripts"
            scripts.mkdir(exist_ok=True)
            for tid in redo:
                if tid.startswith("frame-"):
                    (scripts / "frames").mkdir(exist_ok=True)
                    shutil.copy(self.scripts / "frames" / f"{tid[6:]}.txt", scripts / "frames" / f"{tid[6:]}.txt")
                else:
                    shutil.copy(self.scripts / f"{tid}.txt", scripts / f"{tid}.txt")
        r = eleven.reserve(self.ledger, self.plan_path, scripts, 300000, redo=redo, monthly_credits=441650)
        for tid, sha in r["new"]:
            row = next(x for x in json.loads(self.ledger.read_text())["rows"]
                       if x["take_id"] == tid and x["script_sha256"] == sha and x["status"] == "reserved")
            self.used += row["chars"]
            eleven.settle(self.ledger, tid, f"gen-{tid}-{row['round']}", "flow-1", "session-1", row["chars"],
                          self.used, sha=sha)
        return r

    def import_take(self, *extra):
        return run("import-take", "film-01", "--root", self.root, "--manifest", self.plan_path, "--scripts",
                   self.scripts, "--audio", self.audio, "--engine", "elevenlabs", "--model", "eleven_v3",
                   "--eleven-ledger", self.ledger, *extra)

    def imported(self):
        code, out = self.import_take()
        self.assertEqual(code, 0, out)
        rec = Record.load(self.root)
        job_id = [e for e in rec.data["events"] if e["result"] == "job_target"][-1]["detail"]["job_id"]
        man = json.loads((self.root / "jobs" / job_id / "take-manifest.json").read_text(encoding="utf-8"))
        return rec, job_id, man

    def take_of(self, unit_key, role):
        return next(t for t in self.plan["takes"] if t["role"] == role
                    and any(s["unit_key"] == unit_key for s in t["spans"]))

    def grid(self):
        """{scene_id: [default-grid voice units]}: the grid of cast.json and split-takes (review C1)."""
        plan = json.loads((self.root / "plan.json").read_text())
        return {sc["scene_id"]: cli.voice_units(sc, {"description": ""}, None, "en")
                for sc in plan["plan"]["films"][0]["scenes"]}

    def units(self):
        return [u for us in self.grid().values() for u in us]

    def snapshot(self):
        files = sorted(str(p.relative_to(self.root)) for p in self.root.rglob("*") if p.is_file())
        return files, (self.root / "record.json").read_bytes()


class ManifestShapeTest(_Title):
    def test_v2_manifest_shape(self):
        rec, job_id, man = self.imported()
        self.assertTrue(job_id.startswith("narration-elevenlabs-"))
        for k in ("schema", "job_id", "kind", "target", "engine", "model", "method", "voice_style", "voices",
                  "roster_sha256", "cast_sha256", "cast_voices_sha256", "takes_plan_sha256", "credits", "takes",
                  "units", "cast", "estimated_boundaries", "frames"):
            self.assertIn(k, man, k)
        self.assertEqual(man["schema"], "earnalism.audiovisual-take-import.v2")
        self.assertEqual((man["kind"], man["target"], man["engine"], man["model"]),
                         ("narration", "film-01", "elevenlabs", "eleven_v3"))
        self.assertEqual(man["method"], "eav.take.slice_take+eav.passages.join_passages")
        self.assertIsNone(man["voice_style"])   # the default unit grid (review C1), recorded in unit_grid
        self.assertIn("default", man["unit_grid"])
        self.assertEqual(man["takes_plan_sha256"], sha256_file(self.plan_path))
        self.assertEqual(man["roster_sha256"], sha256_file(self.roster))
        self.assertEqual(man["cast_sha256"], sha256_file(self.root / "specs" / "cast.json"))
        self.assertEqual(man["cast_voices_sha256"], sha256_file(self.root / "specs" / "cast-voices.json"))
        self.assertEqual(set(man["voices"]), {"narrator", "male-1"})
        # lane decision 1: gated, never Parler's expressive key
        self.assertEqual(man["cast"]["schema"], "eav.cast/1")
        self.assertIs(man["cast"]["gated"], True)
        self.assertNotIn("expressive", man["cast"])
        self.assertEqual(man["cast"]["narrator_voice"], "narrator")
        ledger = json.loads(self.ledger.read_text())["rows"]
        settled = {r["take_id"]: r for r in ledger if r["status"] == "generated"}
        self.assertEqual(man["credits"], sum(settled[t["take_id"]]["credits"] for t in man["takes"] + man["frames"]))
        # the measured room tone of the takes' own floor (review I1): the noise floor is -58 dBFS
        self.assertTrue(-66 < man["cast"]["room_tone"]["dbfs"] < -50, man["cast"]["room_tone"])
        # ruling 30 Nov: frames in the same manifest, not as units
        self.assertEqual([(f["kind"], f["take_id"], f["voice"]) for f in man["frames"]],
                         [("title", "frame-title", "narrator"), ("author", "frame-author", "narrator"),
                          ("closing", "frame-closing", "narrator")])
        for f in man["frames"]:
            for k in ("kind", "take_id", "voice", "script", "script_sha256", "audio", "audio_sha256", "chars_billed",
                      "credits", "generation", "voicecheck"):
                self.assertIn(k, f, k)
            self.assertEqual(sha256_file(self.root / f["audio"]), f["audio_sha256"])
            self.assertEqual(sha256_file(self.root / f["script"]), f["script_sha256"])
            self.assertTrue(f["voicecheck"]["passed"], f["voicecheck"])
        self.assertFalse({u["unit_key"] for u in man["units"]} & {f["take_id"] for f in man["frames"]})
        self.assertEqual([t["take_id"] for t in man["takes"]], [t["take_id"] for t in self.plan["takes"]])
        for t in man["takes"]:
            for k in ("take_id", "scene", "voice", "role", "speaker", "script", "script_sha256", "audio",
                      "audio_sha256", "chars_billed", "credits", "generation", "post", "spans", "rate", "channels",
                      "samples", "boundaries", "estimated", "voicecheck"):
                self.assertIn(k, t, (t["take_id"], k))
            self.assertEqual(sha256_file(self.root / t["script"]), t["script_sha256"])
            self.assertEqual(sha256_file(self.root / t["audio"]), t["audio_sha256"])
            self.assertEqual(t["audio_sha256"], sha256_file(self.audio / f"{t['take_id']}.wav"))
            g = t["generation"]
            for k in ("flow_id", "session_id", "generation_id", "model_id", "voice_id", "speed", "generations_count",
                      "ledger_key", "round", "reason"):
                self.assertIn(k, g, k)
            self.assertEqual(g["generation_id"], settled[t["take_id"]]["generation_id"])
            self.assertEqual(g["ledger_key"], settled[t["take_id"]]["key"])
            self.assertEqual((g["round"], g["reason"], g["generations_count"]), (1, "first", 1))
            self.assertIsNone(t["post"])
            self.assertIn("pass", t["voicecheck"])
            self.assertIn("digital_zero", t["voicecheck"]["ran"])      # ruling 30 Nov: what ran
            self.assertNotIn("words", t["voicecheck"]["ran"])          # no transcript: not run, pass None ...
            self.assertIsNone(t["voicecheck"]["pass"])
            self.assertTrue(t["voicecheck"]["passed"])                 # ... and passing
            self.assertFalse(t["voicecheck"].get("failures"), t["voicecheck"])
            self.assertTrue((self.root / t["voicecheck"]["path"]).is_file())
            for b in t["boundaries"]:
                self.assertRegex(b["after"], r"#\d+$")
        units = {u["unit_key"]: u for u in man["units"]}
        self.assertEqual(list(units), [u["unit_key"] for u in self.units()])   # the default grid, in order
        for u in man["units"]:
            for k in ("unit_key", "text", "voice", "segments", "segment_gaps_ms", "wav", "wav_sha256"):
                self.assertIn(k, u, k)
            self.assertEqual(u["wav"], f"narration/{job_id}/{u['unit_key']}.wav")
            self.assertEqual(sha256_file(self.root / u["wav"]), u["wav_sha256"])
            for s in u["segments"]:
                self.assertIn("speaker", s)
                if s["role"] == "narrator":
                    self.assertIsNone(s["speaker"])   # lane decision 2
        self.assertEqual(units["f01s002-001"]["segments"][0]["speaker"], "Giant")
        self.assertEqual(units["f01s002-001"]["segments"][0]["voice"], "male-1")
        for v in ("narrator", "male-1"):
            self.assertTrue((self.root / "film" / "film-01" / "voice" / "takes" / f"voicecheck-profile.{v}.json").is_file())
        # the full _jobs record set (lane decision 5)
        arts = [a for a in rec.data["artifacts"] if a["meta"].get("job_id") == job_id]
        self.assertEqual(sum(a["kind"] == cli.TAKE_JOB for a in arts), 1)
        self.assertEqual(sorted(a["path"] for a in arts if a["kind"] == "narration"), sorted(u["wav"] for u in man["units"]))
        target = next(e["detail"] for e in rec.data["events"] if e["result"] == "job_target")
        self.assertEqual((target["voice"], target["voice_id"], target["credits"]), ("Sakshi", SAKSHI, man["credits"]))
        self.assertEqual(target["voices"], {"narrator": SAKSHI, "male-1": MALE1})
        checked = [e for e in rec.data["events"] if (e["stage"], e["result"]) == ("import", "takes_checked")]
        self.assertEqual(len(checked), 1)
        self.assertEqual(checked[0]["detail"]["credits"], man["credits"])
        acc = [e for e in rec.data["events"] if (e["stage"], e["result"]) == ("import", "accepted")]
        self.assertEqual(acc[-1]["detail"]["manifest_sha256"], sha256_file(self.root / "jobs" / job_id / "take-manifest.json"))
        job = cli._find(rec, job_id)
        self.assertTrue(job["imported"])
        self.assertEqual(cli._latest_job(rec, "narration", "film-01")["job_id"], job_id)
        gens = cli._narration_generators(rec, json.loads((self.root / "plan.json").read_text()), [job_id])
        self.assertTrue(gens)

    def test_mixed_unit_joined(self):
        rec, job_id, man = self.imported()
        u = next(u for u in man["units"] if u["unit_key"] == "f01s001-002")
        nar, giant = self.take_of("f01s001-002", "narrator"), self.take_of("f01s001-002", "character")
        self.assertEqual([(s["role"], s["voice"], s["take_id"]) for s in u["segments"]],
                         [("narrator", "narrator", nar["take_id"]), ("character", "male-1", giant["take_id"])])
        self.assertEqual(u["segments"][1]["speaker"], "Giant")
        self.assertEqual("".join(s["text"] for s in u["segments"]), u["text"])
        self.assertEqual(len(u["segment_gaps_ms"]), 1)
        self.assertTrue(300 <= u["segment_gaps_ms"][0] <= 1200, u["segment_gaps_ms"])
        pieces = [self.root / s["piece"] for s in u["segments"]]
        self.assertEqual([p.name for p in pieces], ["f01s001-002#0.wav", "f01s001-002#1.wav"])
        for s in u["segments"]:
            self.assertEqual(sha256_file(self.root / s["piece"]), s["piece_sha256"])
        wav = self.root / u["wav"]
        self.assertGreater(wav_seconds(wav), sum(wav_seconds(p) for p in pieces) - 0.3)
        from eav import retime
        self.assertLess(voicecheck._zero_run_s(retime.read(wav)), 0.05)   # the seam is room tone, never zero
        # a one-piece unit is its slice, sample for sample
        one = next(u for u in man["units"] if u["unit_key"] == "f01s001-003")
        self.assertEqual(sha256_file(self.root / one["wav"]), sha256_file(self.root / one["segments"][0]["piece"]))

    def test_voice_ids_from_plan_not_flags(self):
        code, out = self.import_take("--voice-id", "SomeOtherVoice0001", "--voice-name", "Other")
        self.assertEqual(code, 2, out)
        self.assertIn("takes plan", out)
        self.assertFalse((self.root / "narration").exists())
        rec, job_id, man = self.imported()
        ids = {t["take_id"]: t["generation"]["voice_id"] for t in man["takes"]}
        for t in self.plan["takes"]:
            self.assertEqual(ids[t["take_id"]], self.plan["voices"][t["voice"]]["voice_id"])
        self.assertEqual(man["voices"]["male-1"]["voice_id"], MALE1)

    def test_failed_take_blocks_scene_only(self):
        bad = self.take_of("f01s002-002", "narrator")
        self.write_take(bad, zeros=True)
        before = self.snapshot()
        code, out = self.import_take()
        self.assertEqual(code, 2, out)
        self.assertIn(bad["take_id"], out)
        self.assertIn("digital_zero", out)
        self.assertIn("f01s002", out)
        self.assertIn("f01s002-002", out)
        self.assertNotIn("f01s001-002", out)   # scene 1 passed and is not blocked
        self.assertEqual(self.snapshot(), before)   # all or nothing: no job, no profile, no record row

    def test_missing_file_writes_nothing(self):
        t = self.plan["takes"][1]
        (self.audio / f"{t['take_id']}.wav").unlink()
        before = self.snapshot()
        code, out = self.import_take()
        self.assertEqual(code, 2, out)
        self.assertIn(t["take_id"], out)
        self.assertNotIn("Traceback", out)
        self.assertEqual(self.snapshot(), before)

    def test_unsettled_take_refused(self):
        rows = json.loads(self.ledger.read_text())
        rows["rows"] = [r for r in rows["rows"] if r["take_id"] != self.plan["takes"][0]["take_id"]]
        self.ledger.write_text(json.dumps(rows))
        before = self.snapshot()
        code, out = self.import_take()
        self.assertEqual(code, 2, out)
        self.assertIn(self.plan["takes"][0]["take_id"], out)
        self.assertIn("ledger", out)
        self.assertEqual(self.snapshot(), before)


class RoundOneTest(_Title):
    """Fix round 1: one unit grid (C1), all-or-nothing traces (M6), --accept."""

    def test_units_on_the_cast_grid_spell_every_scene(self):
        rec, job_id, man = self.imported()
        units = {u["unit_key"]: u for u in man["units"]}
        plan = json.loads((self.root / "plan.json").read_text())
        for sc in plan["plan"]["films"][0]["scenes"]:
            text, _ = eleven.scene_text(sc, "en")
            mine = [u for k, u in units.items() if k.startswith(sc["scene_id"] + "-")]
            self.assertEqual("".join("".join(u["text"].split()) for u in mine), "".join(text.split()))
        long_units = [u for u in man["units"] if u["text"] and u["text"] in LONG]
        self.assertGreater(len(long_units), 1)      # the >200-character sentence is clause units, as in cast.json
        self.assertEqual("".join("".join(u["text"].split()) for u in long_units), "".join(LONG.split()))
        for u in man["units"]:
            for seg in u["segments"]:
                piece = self.root / seg["piece"]
                self.assertTrue(piece.name.startswith(u["unit_key"] + "#"), (u["unit_key"], seg["piece"]))

    def test_failed_filing_leaves_no_ledger_row(self):
        allowance = (self.root / json.loads((self.root / "record.json").read_text())["ledger"]).resolve()
        before_ledger = allowance.read_bytes() if allowance.exists() else None
        before = self.snapshot()
        real = Record.event

        def boom(rec_, stage, result, detail):
            if (stage, result) == ("import", "accepted"):
                raise RuntimeError("disk full")
            return real(rec_, stage, result, detail)
        with mock.patch.object(Record, "event", boom):
            with self.assertRaises(RuntimeError):
                cli.main(["import-take", "film-01", "--root", str(self.root), "--manifest", str(self.plan_path),
                          "--scripts", str(self.scripts), "--audio", str(self.audio), "--engine", "elevenlabs",
                          "--model", "eleven_v3", "--eleven-ledger", str(self.ledger)])
        self.assertEqual(self.snapshot(), before)
        self.assertEqual(allowance.read_bytes() if allowance.exists() else None, before_ledger)

    def test_stale_staging_folder_is_cleaned(self):
        dead = self.root / ".take-dead"
        dead.mkdir()
        (dead / ".pid").write_text("999999999")
        fresh = self.root / ".take-fresh"   # no pid, younger than an hour: maybe another import, kept
        fresh.mkdir()
        self.imported()
        self.assertFalse(dead.exists())
        self.assertTrue(fresh.exists())

    def test_accept_after_listening(self):
        bad = self.take_of("f01s002-002", "narrator")
        self.write_take(bad, zeros=True)
        code, out = self.import_take("--accept", f"{bad['take_id']}=owner listened: the dropout is a breath")
        self.assertEqual(code, 0, out)
        rec = Record.load(self.root)
        job_id = [e for e in rec.data["events"] if e["result"] == "job_target"][-1]["detail"]["job_id"]
        man = json.loads((self.root / "jobs" / job_id / "take-manifest.json").read_text())
        vc = next(t for t in man["takes"] if t["take_id"] == bad["take_id"])["voicecheck"]
        self.assertEqual(vc["accepted"]["failures"], ["digital_zero"])
        self.assertIsNone(vc["pass"])


class JobUnitsTest(_Title):
    def test_status_with_a_parler_cast_beside_an_elevenlabs_narration(self):
        """Regression (thakurda, 5 Dec 2026): `status` read cast_sha256 from an ElevenLabs narration summary, which has
        none, and crashed whenever a Parler cast file was also valid. The cast file is reported as the next narration."""
        from unittest import mock
        self.imported()
        job_cast = {"cast_sha256": "x" * 64, "narrator": {"speaker": "Arnav", "gender": "male", "slot": "primary"},
                    "characters": {}, "segments": []}
        with mock.patch.object(cli.cast, "job_cast", return_value=job_cast):
            code, out = run("status", "--root", self.root)
        self.assertEqual(code, 0, out)
        self.assertIn("next film narration", out)

    def test_job_units_reads_manifest(self):
        rec, job_id, man = self.imported()
        job = cli._find(rec, job_id)
        rows, summary = cli._job_units(rec, job)
        self.assertEqual(sorted(rows), sorted(u["unit_key"] for u in man["units"]))
        self.assertIs(summary["gated"], True)
        self.assertFalse(cli._expressive(rec, job))        # lane decision 1
        self.assertTrue(jobunits.gated(summary))
        st = cli._quality_state(rec, job)   # Task 3: the job is gated (cast.gated), held by the score gate
        self.assertIsNotNone(st)
        self.assertEqual(st["voicecheck"]["failed"], [])
        voices = cli._voices(rec, job)
        self.assertEqual(voices["f01s001-002"]["voice"], "narrator")
        code, out = run("status", "--root", self.root)       # _status_cast tolerates a v2 summary
        self.assertEqual(code, 0, out)
        self.assertIn("male-1", out)
        self.assertIsNone(job["style"])          # callers build the job's own (default) unit grid
        units = self.units()
        timing, prov = cli._measured_track(rec, units, job, self.d / "track.wav")
        self.assertEqual([t["unit_key"] for t in timing], [u["unit_key"] for u in units])
        # review I1: a take seam on a unit edge gets its punctuation-sized room-tone pause; inside a take the units
        # abut (the take's own pause); a scene end gets TAKE_SCENE_PAUSE_MS; the track has no digital zero
        rows_ = {u["unit_key"]: u for u in man["units"]}
        kinds = set()
        for a, b in zip(timing, timing[1:]):
            g = rows_[a["unit_key"]]["gap_after"]
            kinds.add(g["kind"])
            self.assertAlmostEqual(b["start"] - a["end"], g["ms"] / 1000, places=3)
            if g["kind"] == "seam":
                self.assertTrue(400 <= g["ms"] <= 3500, g)
        self.assertEqual(kinds, {"take", "seam", "scene"})
        from eav import retime
        track = retime.read(self.d / "track.wav")
        self.assertLess(voicecheck._zero_run_s(track), 0.05)
        self.assertEqual(prov["take_track"]["room_tone"]["dbfs"], man["cast"]["room_tone"]["dbfs"])
        self.assertEqual(prov["unit_voices"]["f01s001-002"],
                         [{"voice": "narrator", "role": "narrator", "speaker": None},
                          {"voice": "male-1", "role": "character", "speaker": "Giant"}])
        self.assertEqual(prov["speaker_seams"]["f01s001-002"]["segment_gaps_ms"],
                         next(u for u in man["units"] if u["unit_key"] == "f01s001-002")["segment_gaps_ms"])
        self.assertNotIn("expressive", prov)

    def test_scene_voice_cuts_a_v2_job_with_measured_room_tone(self):
        """scene-voice's build (its gate: tests/test_eleven_gate.py) on a v2 job: lead-in and tail use the room tone measured at
        import; the frames are ignored."""
        rec, job_id, man = self.imported()
        job = cli._find(rec, job_id)
        plan = json.loads((self.root / "plan.json").read_text())
        with tempfile.TemporaryDirectory() as td:
            built, prov, scs, docs = cli._build_scene_voices(rec, plan, 1, {"job": job, "digest": "d" * 64,
                                                                            "score": 90.0}, Path(td))
            man1 = json.loads((Path(td) / "f01s001.scene-voice.json").read_text())
            self.assertEqual(man1["room_tone"]["dbfs"], man["cast"]["room_tone"]["dbfs"])
            self.assertEqual([u["unit_key"] for u in man1["units"]], [u["unit_key"] for u in self.grid()["f01s001"]])
            self.assertEqual(len(built), 6)
            rows = [r for r in docs["f01s001"]["timing"] if r["unit_key"] == "f01s001-002"]
            self.assertGreaterEqual(len(rows), 2, docs["f01s001"]["timing"])   # the speaker seam is a breath split
        self.assertFalse((self.root / "film" / "film-01" / "voice" / "f01s001.wav").exists())

    def test_room_tone_from_summary(self):
        x = np.full(48000, 10 ** (-50 / 20), dtype=np.float32)
        self.assertAlmostEqual(jobunits.room_tone({"gated": True, "room_tone": {"span_s": [0.1, 0.5]}},
                                                  track=x, rate=48000)["dbfs"], -50.0, places=1)
        self.assertEqual(jobunits.room_tone({"gated": True, "room_tone": {"dbfs": -60}})["dbfs"], -60)
        f = self.root / "rt.wav"
        write_wav(f, _floor(RATE, 3))
        got = jobunits.room_tone({"gated": True, "room_tone": {"file": "rt.wav"}}, root=self.root)
        self.assertTrue(-70 < got["dbfs"] < -50, got)
        with self.assertRaises(ValueError):
            jobunits.room_tone({"gated": True, "room_tone": {"span_s": [0.0, 0.1]}}, track=np.zeros(9600), rate=48000)
        self.assertEqual(jobunits.room_tone(None)["dbfs"], -62.0)

    def test_redo_changes_takes_set_sha256(self):
        rec, job_id, man = self.imported()
        job = cli._find(rec, job_id)
        rows, _ = cli._job_units(rec, job)
        digest = cli._takes_digest(cli._takes_sha256(rec, job, list(rows), actual=True))
        giant = self.take_of("f01s001-002", "character")
        self.write_take(giant, seed=7, freq=FREQ["male-1"] * 1.02)
        self.reserve_and_settle(redo={giant["take_id"]: "join"})
        code, out = self.import_take("--redo-of", job_id)
        self.assertEqual(code, 0, out)
        rec = Record.load(self.root)
        redo_id = f"{job_id}-u1"
        redo = next(j for j in cli._jobs(rec) if j["job_id"] == redo_id)
        self.assertEqual(redo["redo"], {"source_job_id": job_id, "unit_keys": ["f01s001-002"]})
        self.assertTrue(redo["imported"])
        job = cli._find(rec, job_id)
        self.assertEqual(cli._latest_job(rec, "narration", "film-01")["job_id"], job_id)
        self.assertEqual(sorted(cli._replacements(rec, job)), ["f01s001-002"])
        rounds, pending = cli._redo_history(rec, job)
        self.assertEqual((rounds, pending), ({"f01s001-002": 1}, {}))
        now = cli._takes_digest(cli._takes_sha256(rec, job, list(rows), actual=True))
        self.assertNotEqual(now, digest)
        rman = json.loads((self.root / "jobs" / redo_id / "take-manifest.json").read_text())
        self.assertEqual([t["take_id"] for t in rman["takes"]], [giant["take_id"]])
        self.assertEqual(rman["takes"][0]["generation"]["round"], 2)
        old = next(t for t in man["takes"] if t["take_id"] == giant["take_id"])
        self.assertEqual(rman["replaced_takes"], {giant["take_id"]: [old["audio_sha256"]]})
        nar_piece = next(s for s in rman["units"][0]["segments"] if s["role"] == "narrator")
        self.assertEqual(nar_piece["piece"], f"jobs/{job_id}/pieces/f01s001-002#0.wav")   # the unchanged piece
        # an unchanged audio folder is not a redo
        code, out = self.import_take("--redo-of", job_id)
        self.assertEqual(code, 2, out)
        # an approval bound to the old takes is refused after the redo (owner line and approval file)
        (self.d / "docs").mkdir()
        owner = self.d / "docs" / "OWNER_TASKS.md"
        owner.write_text(f"- Approve {job_id} takes {digest[:12]}\n", encoding="utf-8")
        self.assertTrue(cli._owner_approval(self.root, job_id, digest)["ok"])
        self.assertFalse(cli._owner_approval(self.root, job_id, now)["ok"])
        (self.root / "maison").mkdir()
        (self.root / "maison" / "narration-only-approval.json").write_text(json.dumps(
            {"jobs": [{"job_id": job_id, "takes_set_sha256": digest}]}))
        owner.write_text(f"- Approve {job_id} takes {now[:12]}\n", encoding="utf-8")
        self.assertFalse(cli._owner_approval(self.root, job_id, now)["ok"])

    def test_frame_redo_changes_takes_set_sha256(self):
        """Ruling 30 Nov: the frames count in takes_set_sha256, so a frame redo voids an approval."""
        rec, job_id, man = self.imported()
        job = cli._find(rec, job_id)
        rows, _ = cli._job_units(rec, job)
        takes = cli._takes_sha256(rec, job, list(rows), actual=True)
        self.assertEqual({k for k in takes if k.startswith("frame:")}, {"frame:title", "frame:author", "frame:closing"})
        self.assertEqual(cli._takes_sha256(rec, job, list(rows)), takes)   # recorded == actual
        title = next(f for f in self.plan["frames"] if f["frame"] == "title")
        self.write_frame(title, seed=9)
        self.reserve_and_settle(redo={"frame-title": "owner:clearer"})
        code, out = self.import_take("--redo-of", job_id)
        self.assertEqual(code, 0, out)
        rec = Record.load(self.root)
        job = cli._find(rec, job_id)
        now = cli._takes_sha256(rec, job, list(rows), actual=True)
        self.assertNotEqual(now["frame:title"], takes["frame:title"])
        self.assertEqual({k: v for k, v in now.items() if k != "frame:title"},
                         {k: v for k, v in takes.items() if k != "frame:title"})
        self.assertEqual(cli._replacements(rec, job), {})   # no unit changed

    def test_redo_refused_when_roster_tempo_changed(self):
        rec, job_id, man = self.imported()
        roster = json.loads(self.roster.read_text())
        roster["en"]["narrator"]["post"] = {"atempo": 1.05}
        self.roster.write_text(json.dumps(roster))
        nar = self.take_of("f01s001-003", "narrator")
        self.write_take(nar, seed=11)
        self.reserve_and_settle(redo={nar["take_id"]: "join"})
        before = self.snapshot()
        code, out = self.import_take("--redo-of", job_id)
        self.assertEqual(code, 2, out)
        self.assertIn("atempo", out)
        self.assertEqual(self.snapshot(), before)


class AtempoTest(_Title):
    ATEMPO = 1.1

    def test_atempo_applied_once_and_recorded(self):
        rec, job_id, man = self.imported()
        for t in man["takes"]:
            src = self.audio / f"{t['take_id']}.wav"
            if t["voice"] != "narrator":
                self.assertIsNone(t["post"])
                continue
            self.assertEqual(t["post"]["atempo"], 1.1)
            self.assertEqual(t["post"]["source_audio_sha256"], sha256_file(src))
            self.assertEqual(t["audio_sha256"], sha256_file(src))
            post = self.root / t["post"]["audio"]
            self.assertEqual(sha256_file(post), t["post"]["audio_sha256"])
            self.assertAlmostEqual(wav_seconds(post), wav_seconds(src) / 1.1, delta=0.01 * wav_seconds(src) / 1.1)
            self.assertAlmostEqual(t["samples"] / t["rate"], wav_seconds(post), places=2)
        self.assertEqual(man["voices"]["narrator"]["post"], {"atempo": 1.1})

    def test_atempo_out_of_range_refused(self):
        roster = json.loads(self.roster.read_text())
        roster["en"]["narrator"]["post"] = {"atempo": 1.3}
        self.roster.write_text(json.dumps(roster))
        before = self.snapshot()
        code, out = self.import_take()
        self.assertEqual(code, 2, out)
        self.assertIn("atempo", out)
        self.assertEqual(self.snapshot(), before)


class V1ThroughCliTest(_Title):
    def test_v1_job_reads_through_the_adapter(self):
        """A v1 job (one take per scene, no --manifest) keeps its import; _job_units now gives its rows with the plan's
        text and {"gated": true}, which names no cast (status and _measured_track's provenance unchanged)."""
        v1s, v1a = self.d / "v1-scripts", self.d / "v1-audio"
        v1s.mkdir()
        v1a.mkdir()
        plan = json.loads((self.root / "plan.json").read_text())
        for i, sc in enumerate(plan["plan"]["films"][0]["scenes"]):
            us = cli.voice_units(sc, {"description": ""}, None, "en", cli.CONTINUOUS)
            (v1s / f"{sc['scene_id']}.txt").write_text(" ".join(u["text"] for u in us) + "\n", encoding="utf-8")
            parts = [_floor(int(0.12 * RATE), i)]
            for j, u in enumerate(us):
                if j:
                    parts.append(_floor(int(0.35 * RATE), 40 + j))
                parts.append(_voiced(len(u["text"]) / CPS, FREQ["narrator"], 50 + j))
            write_wav(v1a / f"{sc['scene_id']}.wav", np.concatenate(parts + [_floor(int(0.12 * RATE), 9)]))
        code, out = run("import-take", "film-01", "--root", self.root, "--scripts", v1s, "--audio", v1a,
                        "--engine", "elevenlabs", "--model", "eleven_v3", "--voice-id", SAKSHI, "--voice-name",
                        "Sakshi", "--credits", 100)
        self.assertEqual(code, 0, out)
        rec = Record.load(self.root)
        job = cli._latest_job(rec, "narration", "film-01")
        rows, summary = cli._job_units(rec, job)
        units = [u for sc in plan["plan"]["films"][0]["scenes"]
                 for u in cli.voice_units(sc, {"description": ""}, None, "en", cli.CONTINUOUS)]
        self.assertEqual({k: r["text"] for k, r in rows.items()}, {u["unit_key"]: u["text"] for u in units})
        self.assertEqual(summary, {"gated": True})
        self.assertIsNotNone(cli._quality_state(rec, job))   # Task 3: a v1 ElevenLabs job is gated too
        self.assertEqual(cli._voices(rec, job), {})
        timing, prov = cli._measured_track(rec, units, job, self.d / "v1-track.wav")
        self.assertNotIn("cast", prov)
        self.assertNotIn("unit_voices", prov)
        code, out = run("status", "--root", self.root)
        self.assertEqual(code, 0, out)
        code, out = run("import-take", "film-01", "--root", self.root, "--scripts", v1s, "--audio", v1a,
                        "--engine", "elevenlabs", "--model", "eleven_v3", "--voice-id", SAKSHI, "--voice-name",
                        "Sakshi")
        self.assertEqual(code, 2, out)   # the v1 route still needs --credits
        self.assertIn("--credits", out)


class RealGridTest(unittest.TestCase):
    """C1 on real titles (temp copies of record, plan, source and cast; production/ is only read): the takes plan
    and the import's units use one grid, every scene is spelled exactly and a cast title is not refused."""

    def check(self, slug, scene_ids):
        src = REPO / "production" / "audiovisual" / slug
        if not (src / "plan.json").is_file():
            self.skipTest(f"the {slug} production root is not in this checkout")
        tmp = tempfile.TemporaryDirectory(prefix=f"eav-grid-{slug}-")
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name) / slug
        (root / "specs").mkdir(parents=True)
        rec = json.loads((src / "record.json").read_text(encoding="utf-8"))
        (root / "record.json").write_text(json.dumps(
            {"schema": rec["schema"], "created_at": rec["created_at"], "title_slug": rec["title_slug"],
             "source": rec["source"], "artifacts": [], "events": []}, ensure_ascii=False), encoding="utf-8")
        for name in ("plan.json", "source.json", "specs/cast.json"):
            if (src / name).is_file():
                shutil.copy(src / name, root / name)
        roster = self.enterContext(tempfile.TemporaryDirectory())
        rpath = Path(roster) / "voices-elevenlabs.json"
        rpath.write_text(json.dumps(
            {**ROSTER, "bn": {"narrator": ROSTER["bn"]["narrator"],
                              "male": [{"voice_id": "BnMaleOneVoice00001", "voice_name": "m1", "settings": {}},
                                       {"voice_id": "BnMaleTwoVoice00002", "voice_name": "m2", "settings": {}}],
                              "female": [{"voice_id": "BnFemaleOneVoice001", "voice_name": "f1", "settings": {}},
                                         {"voice_id": "BnFemaleTwoVoice002", "voice_name": "f2", "settings": {}}]}}))
        self.enterContext(mock.patch.object(eleven, "ROSTER", rpath))
        if (root / "specs" / "cast.json").is_file():
            eleven.assign_voices(root)
        tplan = eleven.split_takes(root, "film-01", root / "takes", author="a", closing="c")
        r = Record.load(root)
        plan = json.loads((root / "plan.json").read_text(encoding="utf-8"))
        cast, _ = eleven._cast(root, r.data, plan)
        todo = [(sc["scene_id"], sc) for sc in plan["plan"]["films"][0]["scenes"] if sc["scene_id"] in scene_ids]
        units, pieces, _ = eleven_import._layout(cli, r, todo, plan["language"], cast, tplan)
        for key, sc in todo:
            text, _ = eleven.scene_text(sc, plan["language"])
            mine = [u for u in units if u["scene"] == key]
            want = cli.voice_units(sc, {"description": ""}, None, plan["language"])
            self.assertEqual([u["unit_key"] for u in mine], [u["unit_key"] for u in want], key)
            self.assertEqual("".join("".join(u["text"].split()) for u in mine), "".join(text.split()), key)
            for u in mine:
                for seg in u["segments"]:
                    self.assertEqual(seg["text"].strip(), pieces[seg["piece"]]["text"])
        return units

    def test_bicharak_f01s001_default_grid(self):
        units = self.check("bicharak", {"f01s001"})
        plan = json.loads((BICHARAK / "plan.json").read_text(encoding="utf-8"))
        sc = plan["plan"]["films"][0]["scenes"][0]
        cont = cli.voice_units(sc, {"description": ""}, None, plan["language"], cli.CONTINUOUS)
        self.assertEqual((len(units), len(cont)), (10, 6))   # the review's count: 10 default units, 6 continuous

    def test_thakurda_cast_title_not_refused(self):
        plan = json.loads((REPO / "production" / "audiovisual" / "thakurda" / "plan.json").read_text(encoding="utf-8"))
        cast = json.loads((REPO / "production" / "audiovisual" / "thakurda" / "specs" / "cast.json").read_text())
        scenes = [sc["scene_id"] for sc in plan["plan"]["films"][0]["scenes"]
                  if any(k.startswith(sc["scene_id"] + "-") for k in cast.get("units") or {})][:3]
        units = self.check("thakurda", set(scenes))
        self.assertTrue(any(len(u["segments"]) > 1 for u in units))


class EngineAwareVoicecheckTest(_Title):
    """2 Dec 2026 ruling: an ElevenLabs take is voicechecked with the ElevenLabs limits (eav.voicecheck, engine
    "elevenlabs"): emotion-tag pitch is a flag recorded at takes[].voicecheck.flags, only gross faults block."""

    def long_narrator(self):
        return next(t for t in self.plan["takes"] if t["take_id"] == "f01s002-t02")

    def st(self, n):
        return FREQ["narrator"] * 2 ** (n / 12)

    def test_emotion_tag_take_imports_with_a_flag(self):
        t = self.long_narrator()
        self.write_take(t, freq=self.st(3.0))     # a strong [excited]: 3 st above the voice, Parler's limit is 1.5
        rec, job_id, man = self.imported()
        vc = next(x for x in man["takes"] if x["take_id"] == t["take_id"])["voicecheck"]
        self.assertEqual(vc["failures"], [])
        self.assertNotIn(vc["pass"], (False,))
        self.assertEqual([f["code"] for f in vc["flags"]], ["pitch_median"])
        self.assertEqual(set(vc["flags"][0]), {"code", "t_s", "value"})
        self.assertGreater(vc["flags"][0]["value"], 2.0)
        self.assertIn("clipping", vc["ran"])
        self.assertTrue(jobunits.voicecheck_ok(vc))
        rows = json.loads((self.root / vc["path"]).read_text(encoding="utf-8"))
        self.assertEqual(rows["flags"], vc["flags"])
        for other in man["takes"]:
            self.assertEqual(set(other["voicecheck"]) >= {"pass", "ran", "flags"}, True, other["take_id"])

    def test_emotion_tag_frame_imports_with_a_flag(self):
        f = next(f for f in self.plan["frames"] if f["take_id"] == "frame-closing")
        self.write_frame(f, freq=self.st(-3.0))
        rec, job_id, man = self.imported()
        vc = next(x for x in man["frames"] if x["take_id"] == "frame-closing")["voicecheck"]
        self.assertEqual((vc["failures"], [x["code"] for x in vc["flags"]]), ([], ["pitch_median"]))

    def test_gross_pitch_outlier_blocks_the_import(self):
        t = self.long_narrator()
        self.write_take(t, freq=self.st(voicecheck.ELEVEN_LIMITS["pitch_gross_st"] + 1.5))
        before = self.snapshot()
        code, out = self.import_take()
        self.assertEqual(code, 2, out)
        self.assertIn("failed voicecheck", out)
        self.assertIn("f01s002-t02 (pitch_median)", out)
        self.assertEqual(self.snapshot(), before)

    def test_dropout_still_blocks_the_import(self):
        self.write_take(self.long_narrator(), zeros=True)
        code, out = self.import_take()
        self.assertEqual(code, 2, out)
        self.assertIn("digital_zero", out)


class V1AdapterTest(unittest.TestCase):
    def test_v1_adapter(self):
        man = BICHARAK / "jobs" / V1_JOB / "take-manifest.json"
        if not man.is_file():
            self.skipTest("the bicharak production root is not in this checkout")
        plan = json.loads((BICHARAK / "plan.json").read_text(encoding="utf-8"))
        texts = {u["unit_key"]: u["text"] for sc in plan["plan"]["films"][0]["scenes"]
                 for u in cli.voice_units(sc, {"description": ""}, None, plan["language"], cli.CONTINUOUS)}
        job = {"job_id": V1_JOB, "kind": "narration", "target": "film-01", "manifest": man, "inputs_zip": None}
        rows, summary = jobunits.job_units(job, lambda t: texts if t == "film-01" else {})
        self.assertEqual(len(rows), 108)
        self.assertEqual(summary, {"gated": True})
        self.assertTrue(all(r.get("text") for r in rows.values()))
        self.assertFalse(jobunits.voiced(summary))
        self.assertFalse(jobunits.expressive(summary))
        self.assertTrue(jobunits.gated(summary))


if __name__ == "__main__":
    unittest.main()
