"""eav scene-voice (owner decision C, 30 Nov 2026): the films of the live titles use the owner-approved Parler
narration. `_approved_take_set` is the gate: only the film's current narration, freshly scored at 80 or more on the
actual takes (redone units included), whose quality json, owner's record line and narration-only approval all name
exactly that take set."""
import hashlib
import json
import subprocess
import unittest
from unittest import mock

import numpy as np

from eav import cli, quality, retime, scenevoice, shotplan
from eav.record import Record
from tests import test_expressive, test_narration_bundle, test_quality
from tests.test_cli import run


class ApprovedTakeSetTests(unittest.TestCase):
    setUp = test_quality.GateTests.setUp
    init_and_plan = test_quality.GateTests.init_and_plan
    cast_doc = test_quality.GateTests.cast_doc
    write_cast = test_quality.GateTests.write_cast
    job_json = test_quality.GateTests.job_json
    build = test_quality.GateTests.build
    fake_outputs = test_quality.GateTests.fake_outputs
    imported = test_quality.GateTests.imported
    scored = test_narration_bundle.NarrationOnlyTests.scored
    approve = test_narration_bundle.NarrationOnlyTests.approve

    # ---------------------------------------------------------------- helpers
    def gate(self, job_id="narration-x1", film=1):
        return cli._approved_take_set(Record.load(self.root), job_id, film)

    def refused(self, job_id="narration-x1"):
        with self.assertRaises(cli.Stop) as e:
            self.gate(job_id)
        return e.exception

    def edit_record(self, fn):
        path = self.root / "record.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        fn(data)
        path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

    @staticmethod
    def retake(folder, key):
        """Voice `key` of a fake output folder again at another pitch (same length), manifest updated."""
        wav = folder / f"{key}.wav"
        seconds = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of",
                                        "csv=p=0", str(wav)], capture_output=True, text=True, check=True).stdout)
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", f"sine=f=611:d={seconds}:r=24000",
                        "-ac", "1", str(wav)], check=True)
        man = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
        man["outputs"][wav.name] = hashlib.sha256(wav.read_bytes()).hexdigest()
        (folder / "manifest.json").write_text(json.dumps(man), encoding="utf-8")

    def current_digest(self):
        rec = Record.load(self.root)
        job = cli._find(rec, "narration-x1")
        rows, _ = cli._job_units(rec, job)
        return cli._takes_digest(cli._takes_sha256(rec, job, list(rows), actual=True))

    # ---------------------------------------------------------------- tests
    def test_returns_the_approved_take_set(self):
        self.imported()
        self.approve()
        d = self.scored()
        got = self.gate()
        self.assertEqual(got["job"]["job_id"], "narration-x1")
        self.assertEqual(got["digest"], d["takes_set_sha256"])
        self.assertEqual(got["digest"], self.current_digest())
        self.assertEqual(got["score"], d["score"])
        self.assertEqual(got["quality_path"], self.root / "quality" / "narration-x1.json")

    def test_refuses_a_redo_job_named_directly(self):
        keys, _ = self.imported(score_on_import=False)
        with mock.patch.object(quality, "score_narration",
                               side_effect=lambda *a, **k: test_quality.low_result(keys)):
            code, out = run("score", "narration-x1", "--root", self.root, "--rates", self.rates, "--redo")
        self.assertEqual(code, 0, out)
        self.assertIn("Built narration redo job narration-x1-u1", out)
        e = self.refused("narration-x1-u1")
        self.assertIn("current narration", str(e))
        self.assertIn("narration-x1", str(e))
        self.assertEqual(e.code, 2)
        e = self.refused("narration-nope")
        self.assertIn("current narration", str(e))

    def test_refuses_stale_score(self):
        self.imported()
        self.approve()
        wav = sorted((self.root / "narration" / "narration-x1").glob("*.wav"))[0]
        wav.write_bytes(wav.read_bytes()[:-200] + b"\0" * 200)
        e = self.refused()
        self.assertIn("stale", str(e))
        self.assertEqual(e.code, 2)

    def test_refuses_score_below_80(self):
        self.imported()
        self.approve()

        def low(data):
            ev = [e for e in data["events"] if e["stage"] == "quality" and e["result"] == "scored"][-1]
            ev["detail"]["score"] = 79.0
        self.edit_record(low)
        e = self.refused()
        self.assertEqual(e.code, 5)
        self.assertIn("79.0", str(e))

    def test_refuses_quality_json_of_other_takes(self):
        self.imported()
        self.approve()
        path = self.root / "quality" / "narration-x1.json"
        doc = json.loads(path.read_text(encoding="utf-8"))
        doc["takes_set_sha256"] = "0" * 64
        path.write_text(json.dumps(doc), encoding="utf-8")
        e = self.refused()
        self.assertIn("quality", str(e))
        self.assertIn("quality/narration-x1.json", str(e))
        self.assertEqual(e.code, 2)

    def test_refuses_without_owner_line(self):
        self.imported()
        self.approve(line=False)
        e = self.refused()
        self.assertIn(self.scored()["takes_set_sha256"][:12], str(e))
        self.assertIn("narration-x1", str(e))

    def test_refuses_without_owner_record(self):
        self.imported()
        self.approve()
        (self.d / "docs" / "OWNER_TASKS.md").unlink()
        e = self.refused()
        self.assertIn("docs/OWNER_TASKS.md", str(e))

    def test_refuses_narration_only_approval_of_other_takes(self):
        self.imported()
        self.approve(digest="f" * 64)
        # the owner's line names the current prefix; only the approval file names other takes
        owner = self.d / "docs" / "OWNER_TASKS.md"
        digest = self.scored()["takes_set_sha256"]
        owner.write_text(f"- Approve all: narration-x1 takes {digest[:12]}\n", encoding="utf-8")
        e = self.refused()
        self.assertIn("narration-only-approval.json", str(e))
        self.assertIn(digest, str(e))

    WITHDRAWN = ('    - "Withdraw them": the 7 Parler narration-only Listen items are withdrawn and not published.\n'
                 "      - withdrawn: {job} (thakurda)\n")

    def test_withdrawn_narration_is_never_approved(self):
        """A job named in a `withdrawn: <job_id>` line of the owner's record (the owner's "Withdraw them", 30 Nov 2026)
        is not approved, whatever the approval file or owner line says: the gate refuses it, and status, the
        cinematic flow and orchestrate never offer its scene voice."""
        self.imported()
        self.approve()   # the approval file and the owner line both name exactly these takes
        digest = self.scored()["takes_set_sha256"]
        owner = self.d / "docs" / "OWNER_TASKS.md"
        owner.write_text(owner.read_text(encoding="utf-8") + self.WITHDRAWN.format(job="narration-x1"),
                         encoding="utf-8")
        ap = cli._owner_approval(self.root, "narration-x1", digest)
        self.assertTrue(ap["withdrawn"])
        self.assertFalse(ap["ok"])
        self.assertFalse(ap["exists"])
        self.assertIsNone(ap["approved"])
        e = self.refused()
        self.assertEqual(e.code, 2)
        self.assertIn("withdrawn", str(e))
        self.assertIn("narration-x1", str(e))
        rec = Record.load(self.root)
        self.assertIsNone(cli._parler_voice(rec, self.root, "film-01"))
        self.assertIsNone(cli._scene_voice_argv(rec, self.root, 1, "film-01"))
        code, out = run("scene-voice", "narration-x1", "--root", self.root, "--film", 1)
        self.assertEqual(code, 2, out)
        self.assertIn("withdrawn", out)
        (self.root / "maison" / "narration-only-approval.json").unlink()   # the owner line alone: still withdrawn
        self.assertFalse(cli._owner_approval(self.root, "narration-x1", digest)["ok"])
        self.assertIn("withdrawn", str(self.refused()))

    def test_withdrawal_of_another_job_leaves_the_approval(self):
        """Whole-id match: withdrawing narration-x1-u1 or narration-x10 does not touch narration-x1."""
        self.imported()
        self.approve()
        digest = self.scored()["takes_set_sha256"]
        owner = self.d / "docs" / "OWNER_TASKS.md"
        owner.write_text(owner.read_text(encoding="utf-8") + self.WITHDRAWN.format(job="narration-x1-u1")
                         + "      - withdrawn: narration-x10 (didi)\n", encoding="utf-8")
        ap = cli._owner_approval(self.root, "narration-x1", digest)
        self.assertFalse(ap["withdrawn"])
        self.assertTrue(ap["ok"])
        self.assertTrue(ap["exists"])
        self.assertEqual(ap["approved"], digest)
        self.assertEqual(self.gate()["digest"], digest)
        rec = Record.load(self.root)
        self.assertEqual(cli._scene_voice_argv(rec, self.root, 1, "film-01")[:2], ["scene-voice", "narration-x1"])

    def test_approval_file_is_optional(self):
        self.imported()
        self.approve()
        (self.root / "maison" / "narration-only-approval.json").unlink()
        self.assertEqual(self.gate()["digest"], self.scored()["takes_set_sha256"])

    def test_honours_replaced_units(self):
        keys, _ = self.imported(score_on_import=False)
        before = self.current_digest()
        with mock.patch.object(quality, "score_narration",
                               side_effect=lambda *a, **k: test_quality.low_result(keys)):
            code, out = run("score", "narration-x1", "--root", self.root, "--rates", self.rates, "--redo")
        self.assertEqual(code, 0, out)
        folder = self.fake_outputs("narration-x1-u1")
        self.retake(folder, keys[0])   # a new take: other bytes than the take it replaces
        code, out = run("import", "narration-x1-u1", "--root", self.root, "--from", folder, "--units", 0.5)
        self.assertEqual(code, 0, out)
        rec = Record.load(self.root)
        self.assertEqual(sorted(cli._replacements(rec, cli._find(rec, "narration-x1"))), sorted(keys[:2]))
        code, out = run("score", "narration-x1", "--root", self.root)
        self.assertEqual(code, 0, out)
        self.approve()
        got = self.gate()
        rec = Record.load(self.root)
        job = cli._find(rec, "narration-x1")
        takes = cli._takes_sha256(rec, job, keys, actual=True)
        redo_take = self.root / "narration" / "narration-x1-u1" / f"{keys[0]}.wav"
        self.assertEqual(takes[keys[0]], hashlib.sha256(redo_take.read_bytes()).hexdigest())
        self.assertEqual(got["digest"], cli._takes_digest(takes))
        self.assertNotEqual(got["digest"], before)

    # ---------------------------------------------------------------- fix round 1 (review minors 5-7)
    def test_refuses_a_title_without_the_expressive_layer(self):
        units = self.init_and_plan()
        self.write_cast(self.cast_doc(units, tone=False))
        code, out = run("job", "narration", "--root", self.root, "--rates", self.rates, "--job-id", "narration-x1")
        self.assertEqual(code, 0, out)
        folder = self.fake_outputs("narration-x1")
        code, out = run("import", "narration-x1", "--root", self.root, "--from", folder, "--units", 0.5)
        self.assertEqual(code, 0, out)
        e = self.refused()
        self.assertIn("not a gated narration", str(e))
        self.assertNotIn("Parler", str(e))   # engine-neutral wording (ElevenLabs plan Task 3)
        self.assertEqual(e.code, 2)

    def test_refuses_an_unreadable_quality_json(self):
        self.imported()
        self.approve()
        (self.root / "quality" / "narration-x1.json").write_text("{not json", encoding="utf-8")
        e = self.refused()
        self.assertEqual(e.code, 2)

    def test_owner_line_of_another_job_id_does_not_count(self):
        self.imported()
        self.approve()
        digest = self.scored()["takes_set_sha256"]
        (self.d / "docs" / "OWNER_TASKS.md").write_text(
            f"- Approve all: narration-x1-u1 takes {digest[:12]}\n", encoding="utf-8")
        e = self.refused()
        self.assertIn("has no line naming narration-x1", str(e))


class SceneVoiceTests(unittest.TestCase):
    """Task 4: eav scene-voice cuts every scene voice and its timing from the approved take set."""
    setUp = test_quality.GateTests.setUp
    cast_doc = test_quality.GateTests.cast_doc
    write_cast = test_quality.GateTests.write_cast
    job_json = test_quality.GateTests.job_json
    build = test_quality.GateTests.build
    fake_outputs = test_quality.GateTests.fake_outputs
    imported = test_quality.GateTests.imported
    scored = test_narration_bundle.NarrationOnlyTests.scored
    approve = test_narration_bundle.NarrationOnlyTests.approve

    def init_and_plan(self):
        """test_expressive's title planned at 20 wpm: two scenes in film 1."""
        self.assertEqual(run("init", "--pipeline", "legacy", self.src, "--root", self.root, "--slug", test_expressive.TITLE)[0], 0)
        self.assertEqual(run("plan", "--root", self.root, "--wpm", 20)[0], 0)
        return cli._plan_units(json.loads((self.root / "plan.json").read_text()))

    def scene_voice(self, *extra):
        return run("scene-voice", "narration-x1", "--root", self.root, "--film", 1, *extra)

    def ready(self):
        self.imported()
        self.approve()
        code, out = self.scene_voice()
        self.assertEqual(code, 0, out)
        return out

    def plan(self):
        return json.loads((self.root / "plan.json").read_text(encoding="utf-8"))

    def scenes(self):
        return self.plan()["plan"]["films"][0]["scenes"]

    def voice_dir(self):
        return self.root / "film" / "film-01" / "voice"

    def outputs(self):
        film_dir = self.root / "film" / "film-01"
        out = []
        for sc in self.scenes():
            sid = sc["scene_id"]
            out += [self.voice_dir() / f"{sid}.wav", self.voice_dir() / f"{sid}.scene-voice.json",
                    cli._timing_path(film_dir, sid)]
        return out

    def test_builds_every_scene_voice_and_timing(self):
        out = self.ready()
        digest = self.scored()["takes_set_sha256"]
        lang = self.plan()["language"]
        self.assertGreaterEqual(len(self.scenes()), 2)
        for sc in self.scenes():
            sid = sc["scene_id"]
            wav = self.voice_dir() / f"{sid}.wav"
            self.assertTrue(wav.is_file(), sid)
            man = json.loads((self.voice_dir() / f"{sid}.scene-voice.json").read_text(encoding="utf-8"))
            self.assertEqual(man["schema"], "earnalism.audiovisual-scene-voice.v1")
            self.assertEqual((man["job_id"], man["takes_set_sha256"]), ("narration-x1", digest))
            self.assertEqual(man["wav_sha256"], hashlib.sha256(wav.read_bytes()).hexdigest())
            self.assertAlmostEqual(man["units"][0]["start"], 0.85, places=6)
            length = len(retime.read(wav)) / retime.SR
            self.assertAlmostEqual(length - man["units"][-1]["end"], 2.0, delta=0.001)
            tf = json.loads(cli._timing_path(self.root / "film" / "film-01", sid).read_text(encoding="utf-8"))
            self.assertEqual(tf["schema"], cli.TIMING_SCHEMA)
            self.assertEqual(tf["source"], "scene_voice")
            self.assertEqual(tf["voice_sha256"], man["wav_sha256"])
            self.assertAlmostEqual(tf["lead_in_s"], 0.85, places=3)
            self.assertAlmostEqual(tf["tail_s"], 2.0, places=3)
            text, _ = cli._scene_text(sc, lang)
            words = shotplan._words("".join(r["text"] for r in tf["timing"]))
            self.assertEqual(words, shotplan._words(text))
            self.assertEqual(words, shotplan._words(sc["text"]))
            shotplan.beats(text, tf["timing"])
        rec = Record.load(self.root)
        [ev] = [e["detail"] for e in rec.data["events"] if e["stage"] == "scene_voice" and e["result"] == "built"]
        self.assertEqual((ev["target"], ev["job_id"], ev["takes_set_sha256"]), ("film-01", "narration-x1", digest))
        self.assertEqual(ev["scenes"], [sc["scene_id"] for sc in self.scenes()])
        kinds = [a["kind"] for a in rec.data["artifacts"]]
        self.assertEqual(kinds.count("scene_voice"), len(self.scenes()))
        self.assertEqual(kinds.count("scene_timing"), len(self.scenes()))
        self.assertIn(digest[:12], out)

    def test_inner_pauses_equal_listen(self):
        self.ready()
        rec = Record.load(self.root)
        job = cli._find(rec, "narration-x1")
        plan = self.plan()
        units = [u for sc in self.scenes()
                 for u in cli.voice_units(sc, {"description": ""}, None, plan["language"])]
        track_wav = self.d / "listen.wav"
        timing, _ = cli._measured_track(rec, units, job, track_wav)
        track = retime.read(track_wav)
        self.assertEqual(track.dtype, np.float32)
        at = {t["unit_key"]: t for t in timing}
        lead = int(round(0.85 * retime.SR))
        for sc in self.scenes():
            sid = sc["scene_id"]
            man = json.loads((self.voice_dir() / f"{sid}.scene-voice.json").read_text(encoding="utf-8"))
            keys = [u["unit_key"] for u in man["units"]]
            a = int(round(at[keys[0]]["start"] * retime.SR))
            b = int(round(at[keys[-1]]["end"] * retime.SR))
            x = retime.read(self.voice_dir() / f"{sid}.wav")
            self.assertTrue(np.array_equal(x[lead:lead + (b - a)], track[a:b]), sid)

    def test_rerun_rewrites_nothing(self):
        self.ready()
        before = {p: (p.stat().st_mtime_ns, hashlib.sha256(p.read_bytes()).hexdigest()) for p in self.outputs()}
        n = len(Record.load(self.root).data["artifacts"])
        code, out = self.scene_voice()
        self.assertEqual(code, 0, out)
        self.assertIn("unchanged", out)
        after = {p: (p.stat().st_mtime_ns, hashlib.sha256(p.read_bytes()).hexdigest()) for p in self.outputs()}
        self.assertEqual(before, after)
        rec = Record.load(self.root)
        self.assertEqual(len([e for e in rec.data["events"] if e["stage"] == "scene_voice"]), 1)
        self.assertEqual(len(rec.data["artifacts"]), n)

    def test_refusal_writes_nothing(self):
        self.imported()
        code, out = self.scene_voice()
        self.assertEqual(code, 2, out)
        self.assertFalse(self.voice_dir().exists())
        self.assertFalse((self.root / "film" / "film-01" / "shots").exists())
        self.assertEqual([e for e in Record.load(self.root).data["events"] if e["stage"] == "scene_voice"], [])

    def test_never_writes_text(self):
        self.imported()
        self.approve()
        shas = {n: hashlib.sha256((self.root / n).read_bytes()).hexdigest() for n in ("plan.json", "source.json")}
        texts = {sc["scene_id"]: sc["text"] for sc in self.scenes()}
        seen = []
        real = scenevoice.scene_units

        def check(scene, units):
            self.assertEqual(scene["text"], texts[scene["scene_id"]])
            seen.append(scene["scene_id"])
            return real(scene, units)
        with mock.patch.object(scenevoice, "scene_units", side_effect=check):
            code, out = self.scene_voice()
        self.assertEqual(code, 0, out)
        self.assertEqual(sorted(seen), sorted(texts))
        self.assertEqual({sc["scene_id"]: sc["text"] for sc in self.scenes()}, texts)
        self.assertEqual(shas, {n: hashlib.sha256((self.root / n).read_bytes()).hexdigest()
                                for n in ("plan.json", "source.json")})

    def test_boundary_inside_a_unit_without_pause_is_refused(self):
        self.imported()
        self.approve()
        real = cli.voice_units
        first = self.scenes()[0]["scene_id"]

        def shifted(sc, *a, **k):   # scene 1's units run one word into scene 2's text, scene 2's lose it
            units = real(sc, *a, **k)
            if sc["scene_id"] == first:
                nxt = real(self.scenes()[1], *a, **k)
                units[-1] = dict(units[-1], text=units[-1]["text"] + " " + nxt[0]["text"].split()[0])
            elif sc["scene_id"] == self.scenes()[1]["scene_id"]:
                units[0] = dict(units[0], text=" ".join(units[0]["text"].split()[1:]))
            return units
        with mock.patch.object(cli, "voice_units", side_effect=shifted):
            code, out = self.scene_voice()
        self.assertEqual(code, 2, out)
        self.assertIn(f"scene {first}: boundary inside unit {first}-", out)
        self.assertIn("has no measured pause of at least 0.15 s within tolerance of its text position", out)
        self.assertFalse(self.voice_dir().exists())

    # ---------------------------------------------------------------- Task 5: scene-timing reads the manifest
    def test_scene_timing_rederives_scene_voice_timing(self):
        self.ready()
        film_dir = self.root / "film" / "film-01"
        for sc in self.scenes():
            sid = sc["scene_id"]
            tf = cli._timing_path(film_dir, sid)
            before = tf.read_bytes()
            code, out = run("scene-timing", "--root", self.root, "--film", 1, "--scene", sid)
            self.assertEqual(code, 0, out)
            self.assertIn("scene-voice", out)
            self.assertEqual(tf.read_bytes(), before)

    def test_scene_timing_refuses_edited_scene_voice(self):
        self.ready()
        sid = self.scenes()[0]["scene_id"]
        wav = self.voice_dir() / f"{sid}.wav"
        b = bytearray(wav.read_bytes())
        b[len(b) // 2] ^= 0x01   # one sample changed
        wav.write_bytes(bytes(b))
        code, out = run("scene-timing", "--root", self.root, "--film", 1, "--scene", sid)
        self.assertEqual(code, 2, out)
        self.assertIn(f"{sid}.scene-voice.json", out)

    # ---------------------------------------------------------------- Task 6: the flow accepts the scene voice
    def state(self, n=0):
        rec = Record.load(self.root)
        return cli.scene_state(rec, self.root, 1, self.scenes()[n]["scene_id"])

    def test_status_names_scene_voice_not_eleven(self):
        self.imported()
        self.approve()
        nxt = cli.next_action(self.root)
        self.assertIn("scene-voice narration-x1", nxt)
        self.assertNotIn("Eleven", nxt)
        self.assertNotIn("voice.json", nxt)
        state, text = self.state()
        self.assertEqual(state, "voice")
        self.assertIn(f"takes {self.scored()['takes_set_sha256'][:12]}", text)

    def test_cinematic_when_narration_only_approval_names_job(self):
        self.imported()
        rec = Record.load(self.root)
        self.assertFalse(cli._cinematic(rec, self.root, "film-01"))   # main flow kept
        self.approve()
        self.assertTrue(cli._cinematic(Record.load(self.root), self.root, "film-01"))
        path = self.root / "maison" / "narration-only-approval.json"
        doc = json.loads(path.read_text(encoding="utf-8"))
        doc["jobs"][0]["job_id"] = "narration-other"
        path.write_text(json.dumps(doc), encoding="utf-8")
        self.assertFalse(cli._cinematic(Record.load(self.root), self.root, "film-01"))

    def test_scene_state_after_scene_voice_is_paper_edit(self):
        self.ready()
        for n in range(len(self.scenes())):
            self.assertEqual(self.state(n)[0], "paper_edit")

    def test_stale_scene_voice_is_voice_state(self):
        keys = None
        self.ready()
        keys = [u["unit_key"] for u in self.job_json("narration-x1")["units"]]
        with mock.patch.object(quality, "score_narration",
                               side_effect=lambda *a, **k: test_quality.low_result(keys)):
            code, out = run("score", "narration-x1", "--root", self.root, "--rates", self.rates, "--redo")
        self.assertEqual(code, 0, out)
        folder = self.fake_outputs("narration-x1-u1")
        ApprovedTakeSetTests.retake(folder, keys[0])
        code, out = run("import", "narration-x1-u1", "--root", self.root, "--from", folder, "--units", 0.5)
        self.assertEqual(code, 0, out)
        code, out = run("score", "narration-x1", "--root", self.root)
        self.assertEqual(code, 0, out)
        state, text = self.state()
        self.assertEqual(state, "voice")
        self.assertIn("rebuild", text.lower())
        self.assertIn("scene-voice narration-x1", text)
        # an edited voice wav is stale too
        self.approve()
        code, out = self.scene_voice()
        self.assertEqual(code, 0, out)
        self.assertEqual(self.state()[0], "paper_edit")
        wav = self.voice_dir() / f"{self.scenes()[0]['scene_id']}.wav"
        b = bytearray(wav.read_bytes())
        b[len(b) // 2] ^= 0x01
        wav.write_bytes(bytes(b))
        state, text = self.state()
        self.assertEqual(state, "voice")
        self.assertIn("rebuild", text.lower())

    def test_owner_line_without_approval_file_offers_scene_voice(self):
        """Fix round 2 (review I1): one definition of "approved" for the gate and for status."""
        self.imported()
        self.approve()
        (self.root / "maison" / "narration-only-approval.json").unlink()
        (self.root / "film" / "film-01" / "voice").mkdir(parents=True)   # would otherwise show the Eleven text
        rec = Record.load(self.root)
        self.assertTrue(cli._cinematic(rec, self.root, "film-01"))
        state, text = self.state()
        self.assertEqual(state, "voice")
        self.assertIn("scene-voice narration-x1", text)
        self.assertNotIn("Eleven", text)
        nxt = cli.next_action(self.root)
        self.assertIn("scene-voice narration-x1", nxt)
        self.assertNotIn("Eleven", nxt)
        self.assertEqual(cli._scene_voice_argv(rec, self.root, 1, "film-01")[:2], ["scene-voice", "narration-x1"])
        self.assertEqual(cli._approved_take_set(rec, "narration-x1", 1)["digest"], self.scored()["takes_set_sha256"])
        # an owner line naming another job id (whole-id match) is no approval
        digest = self.scored()["takes_set_sha256"]
        (self.d / "docs" / "OWNER_TASKS.md").write_text(f"- narration-x1-u1 takes {digest[:12]}\n", encoding="utf-8")
        self.assertIsNone(cli._parler_voice(Record.load(self.root), self.root, "film-01"))
        self.assertIn("Eleven v4", self.state()[1])

    def test_built_scene_voice_is_not_current_once_the_approval_stops_matching(self):
        """PR #91 review M1: the scene voice counts as current only while the owner's approval names its takes."""
        self.ready()
        self.assertEqual(self.state()[0], "paper_edit")
        path = self.root / "maison" / "narration-only-approval.json"
        doc = json.loads(path.read_text(encoding="utf-8"))
        doc["jobs"][0]["takes_set_sha256"] = "f" * 64   # the approval now names other takes
        path.write_text(json.dumps(doc), encoding="utf-8")
        state, text = self.state()
        self.assertEqual(state, "voice")
        self.assertIn("approval names other takes", text)

    def test_without_approval_eleven_text_stays(self):
        self.imported()
        (self.root / "film" / "film-01" / "voice").mkdir(parents=True)   # the title chose the cinematic flow
        state, text = self.state()
        self.assertEqual(state, "voice")
        self.assertIn("Eleven v4", text)
        self.assertNotIn("scene-voice", text)

    # ---------------------------------------------------------------- fix round 2 (review minors 5, 6)
    def test_manifest_holds_each_unit_text_and_scene_timing_refuses_other_words(self):
        self.ready()
        sc = self.scenes()[0]
        sid = sc["scene_id"]
        path = self.voice_dir() / f"{sid}.scene-voice.json"
        man = json.loads(path.read_text(encoding="utf-8"))
        units = {u["unit_key"]: u for u in cli.voice_units(sc, {"description": ""}, None, self.plan()["language"])}
        for u in man["units"]:
            self.assertEqual(u["text_sha256"], hashlib.sha256(units[u["unit_key"]]["text"].encode("utf-8")).hexdigest())
        man["units"][0]["text_sha256"] = "0" * 64   # the words of the voice are not the unit's words now
        path.write_text(json.dumps(man, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        code, out = run("scene-timing", "--root", self.root, "--film", 1, "--scene", sid)
        self.assertEqual(code, 2, out)
        self.assertIn(f"{sid}.scene-voice.json", out)
        self.assertIn("other words", out)

    def test_rates_flag_prints_the_film_estimate_line(self):
        self.imported()
        self.approve()
        code, out = self.scene_voice("--rates", self.rates)
        self.assertEqual(code, 0, out)
        self.assertIn("Film estimate: not available", out)   # the fixture's rates.json measures no stills


class TruncationGateTests(unittest.TestCase):
    """PR #91 review I1: scene-voice holds the takes to Listen's two truncation gates (the score's `truncation` lines
    and qc.narration_suspects), honouring only the owner's --accept-qc, as bundle-audio --narration-only does."""
    setUp = test_quality.GateTests.setUp
    init_and_plan = test_quality.GateTests.init_and_plan
    cast_doc = test_quality.GateTests.cast_doc
    write_cast = test_quality.GateTests.write_cast
    job_json = test_quality.GateTests.job_json
    build = test_quality.GateTests.build
    fake_outputs = test_quality.GateTests.fake_outputs
    imported = test_quality.GateTests.imported
    scored = test_narration_bundle.NarrationOnlyTests.scored
    approve = test_narration_bundle.NarrationOnlyTests.approve

    def flagged(self):
        """Scored at 90 (passing) with the first unit flagged truncation (a silent or rushed line)."""
        keys, _ = self.imported(score_on_import=False)
        with mock.patch.object(quality, "score_narration",
                               side_effect=lambda *a, **k: test_quality.low_result(keys, score=90.0,
                                                                                   action_keys=keys[:1])):
            code, out = run("score", "narration-x1", "--root", self.root)
        self.assertEqual(code, 0, out)
        self.approve()
        return keys

    def gate(self, accept=None):
        return cli._approved_take_set(Record.load(self.root), "narration-x1", 1, accept_qc=accept)

    def test_score_truncation_line_is_refused_unless_the_owner_accepted_it(self):
        keys = self.flagged()
        with self.assertRaises(cli.Stop) as e:
            self.gate()
        self.assertEqual(e.exception.code, 5)
        self.assertIn(keys[0], str(e.exception))
        self.assertIn("--accept-qc", e.exception.next_action)
        self.assertEqual(self.gate(accept={keys[0]})["digest"], self.scored()["takes_set_sha256"])
        # the CLI: refused, then the owner's --accept-qc is recorded on the build event
        code, out = run("scene-voice", "narration-x1", "--root", self.root, "--film", 1)
        self.assertEqual(code, 5, out)
        self.assertFalse((self.root / "film" / "film-01" / "voice").exists())
        code, out = run("scene-voice", "narration-x1", "--root", self.root, "--film", 1, "--accept-qc", keys[0])
        self.assertEqual(code, 0, out)
        ev = [e["detail"] for e in Record.load(self.root).data["events"] if e["stage"] == "scene_voice"][-1]
        self.assertEqual(ev["qc_accepted"], [keys[0]])
        self.assertEqual(self.gate()["job"]["job_id"], "narration-x1")   # recorded: orchestrate's argv passes

    def test_an_acceptance_recorded_by_bundle_audio_counts_for_the_same_takes(self):
        keys = self.flagged()
        digest = self.scored()["takes_set_sha256"]
        rec = Record.load(self.root)
        rec.event("bundle_audio", "narration_only", {"jobs": [{"job_id": "narration-x1", "takes_set_sha256": "0" * 64}],
                                                     "qc_accepted": [keys[0]]})
        with self.assertRaises(cli.Stop):   # recorded for other takes: never counts
            self.gate()
        rec.event("bundle_audio", "narration_only", {"jobs": [{"job_id": "narration-x1", "takes_set_sha256": digest}],
                                                     "qc_accepted": [keys[0]]})
        self.assertEqual(self.gate()["digest"], digest)

    def test_suspect_truncated_unit_is_refused_unless_accepted(self):
        self.imported()
        self.approve()
        key = self.job_json("narration-x1")["units"][0]["unit_key"]
        suspect = [{"unit_key": key, "chars": 50, "seconds": 29.5, "chars_per_s": 1.7, "reasons": ["≥ 29.0 s"]}]
        with mock.patch.object(cli.qc, "narration_suspects", return_value=suspect):
            with self.assertRaises(cli.Stop) as e:
                self.gate()
            self.assertEqual(e.exception.code, 5)
            self.assertIn("suspect_truncated", str(e.exception))
            self.assertEqual(self.gate(accept={key})["job"]["job_id"], "narration-x1")
