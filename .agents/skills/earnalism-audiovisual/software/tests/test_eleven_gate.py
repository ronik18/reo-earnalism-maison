"""The engine-aware score gate on ElevenLabs jobs (ElevenLabs plan Task 3; design §9, §10).

One ElevenLabs narration per title serves Listen and the film, so `eav score`, `_quality_state` and scene-voice must
hold a gated ElevenLabs job (cast.gated, no `expressive` key; a v1 job such as bicharak's 0bca7520 too) as they hold a
Parler one: the job is the film's current narration, freshly scored at 80 or more with the ElevenLabs limits, every
take's voicecheck passed (or the owner accepted it after listening), the takes equal quality/<job>.json's
takes_set_sha256, and the owner's record names the job with the digest. No network, no credits."""
import json
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import numpy as np

from eav import cli, eleven, jobunits, quality
from eav.record import Record
from tests import test_eleven_import as tei
from tests.test_eleven_import import run


class _Gate(tei._Title):
    def v2(self, score=True):
        """The imported v2 job (import-take --manifest does not score it) and, unless score=False, `eav score` of it."""
        rec, job_id, man = self.imported()
        if score:
            code, out = run("score", job_id, "--root", self.root)
            self.assertEqual(code, 0, out)
            rec = Record.load(self.root)
        return rec, cli._find(rec, job_id), job_id, man

    def approve(self, job_id, line=True, extra=""):
        """The owner's record (docs/OWNER_TASKS.md above the title root) naming the job with the current takes."""
        rec = Record.load(self.root)
        digest = cli._quality_state(rec, cli._find(rec, job_id), actual=True)["digest"]
        owner = self.d / "docs" / "OWNER_TASKS.md"
        owner.parent.mkdir(parents=True, exist_ok=True)
        owner.write_text("# Owner tasks\n\n" + (f"- Approve all: {job_id} takes {digest[:12]}\n" if line else "")
                         + extra, encoding="utf-8")
        return digest

    def v2_file(self, job_id, digest, listened=True, schema=None, **over):
        """maison/narration-only-approval.json as the owner's v2 approval of the takes (design §10); only what
        scene-voice reads is here (the bundle checks the rest)."""
        from eav import narration_bundle
        doc = {"schema": schema or narration_bundle.APPROVAL_SCHEMA_V2,
               "jobs": [{"job_id": job_id, "takes_set_sha256": digest}],
               "owner_listen": {"listened_in_full": listened, "file_sha256": "a" * 64}}
        doc.update(over)
        path = self.root / "maison" / "narration-only-approval.json"
        path.parent.mkdir(exist_ok=True)
        path.write_text(json.dumps(doc), encoding="utf-8")
        return path

    def scene_voice(self, job_id):
        return run("scene-voice", job_id, "--root", self.root, "--film", 1)

    def edit_manifest(self, job_id, fn):
        path = self.root / "jobs" / job_id / "take-manifest.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        fn(data)
        path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")


class GatedTest(_Gate):
    def test_eleven_job_is_gated(self):
        rec, job, job_id, man = self.v2(score=False)
        self.assertNotIn("expressive", man["cast"])
        self.assertTrue(cli._gated(rec, job))
        self.assertFalse(cli._expressive(rec, job))   # Parler's expressive layer only: _measured_track is unchanged
        self.assertEqual(cli._engine(job), "elevenlabs")
        st = cli._quality_state(rec, job)
        self.assertIsNotNone(st)
        self.assertFalse(st["fresh"])   # import-take --manifest does not score: eav score does
        nxt = cli._quality_next(rec, job, f"--root {self.root}")
        self.assertTrue(nxt.startswith(f"{cli.PROG} score {job_id} --root"), nxt)
        self.assertNotIn("--rates", nxt.split("(")[0])   # Parler's redo builder takes --rates; this job has none
        code, out = run("score", job_id, "--root", self.root)
        self.assertEqual(code, 0, out)
        rec = Record.load(self.root)
        st = cli._quality_state(rec, job)
        # scored with the ElevenLabs limits and the raw takes
        self.assertTrue(st["fresh"], st)
        self.assertTrue(st["passed"], st["result"]["flagged"])
        self.assertGreaterEqual(st["score"], quality.QUALITY_MIN)
        self.assertEqual(st["voicecheck"]["failed"], [])
        self.assertEqual(st["voicecheck"]["takes"], len(man["takes"]) + len(man["frames"]))
        self.assertIn("digital_zero", st["voicecheck"]["ran"])
        self.assertEqual(len(st["voicecheck"]["words_not_run"]), st["voicecheck"]["takes"])   # no transcript
        ev = [e["detail"] for e in rec.data["events"] if (e["stage"], e["result"]) == ("quality", "scored")]
        self.assertEqual(len(ev), 1)
        self.assertFalse(ev[0]["expressive"])
        doc = json.loads((self.root / ev[0]["path"]).read_text(encoding="utf-8"))
        self.assertEqual(doc["schema"], "eav.quality/1")
        self.assertEqual(doc["lines"], len(man["units"]))
        self.assertEqual(doc["takes_set_sha256"], st["digest"])
        self.assertFalse(doc["expressive"])

    def test_score_command_prints_voicecheck_and_writes_the_json(self):
        rec, job, job_id, man = self.v2(score=False)
        code, out = run("score", job_id, "--root", self.root)
        self.assertEqual(code, 0, out)
        self.assertIn("raw takes", out)
        self.assertIn(f"voicecheck: {len(man['takes']) + len(man['frames'])} take(s), 0 failed", out)
        self.assertIn("words check did not run", out)
        self.assertTrue((self.root / "quality" / f"{job_id}.json").is_file())
        code, out = run("status", "--root", self.root)
        self.assertEqual(code, 0, out)
        self.assertIn(f"quality {job_id} film-01", out)
        self.assertIn("ok", out)

    def test_voicecheck_failure_holds_the_gate(self):
        rec, job, job_id, man = self.v2()
        tid = man["takes"][1]["take_id"]

        def fail(m):
            vc = next(t for t in m["takes"] if t["take_id"] == tid)["voicecheck"]
            vc.update({"pass": False, "passed": False, "failures": ["digital_zero"]})
        self.edit_manifest(job_id, fail)
        self.approve(job_id)
        rec = Record.load(self.root)
        st = cli._quality_state(rec, cli._find(rec, job_id), actual=True)
        self.assertTrue(st["fresh"])
        self.assertFalse(st["passed"])
        self.assertEqual(st["voicecheck"]["failed"], [{"take_id": tid, "failures": ["digital_zero"]}])
        code, out = self.scene_voice(job_id)
        self.assertEqual(code, 5, out)
        self.assertIn("voicecheck failed", out)
        self.assertIn(tid, out)
        self.assertIn("digital_zero", out)
        self.assertIn("eleven reserve --redo", out)
        # --accept-score never waives a failed take
        err = None
        try:
            cli._quality_gate(rec, cli._find(rec, job_id), mock.Mock(accept_score=st["score"]), "film film-01")
        except cli.Stop as e:
            err = e
        self.assertIsNotNone(err)
        self.assertEqual(err.code, 5)
        self.assertIn(tid, str(err))
        self.assertIn(tid, cli._quality_next(rec, cli._find(rec, job_id), "--root x") or "")

    def test_voicecheck_pass_none_and_owner_acceptance_pass(self):
        ok = jobunits.voicecheck_ok
        self.assertTrue(ok({"pass": None, "passed": True, "failures": []}))      # words not run, nothing failed
        self.assertTrue(ok({"pass": True, "failures": []}))
        self.assertTrue(ok({"pass": None, "failures": [], "accepted": {"reason": "heard"}}))
        self.assertTrue(ok({"pass": None, "failures": ["digital_zero"], "accepted": {"reason": "heard"}}))
        self.assertFalse(ok({"pass": False, "failures": ["tail"]}))
        self.assertFalse(ok({"pass": None, "failures": ["tail"]}))
        self.assertFalse(ok({"pass": None, "passed": False, "failures": []}))
        self.assertFalse(ok(None))   # a take with no voicecheck record is unchecked
        rec, job, job_id, man = self.v2()
        tid = man["takes"][0]["take_id"]

        def accept(m):
            vc = next(t for t in m["takes"] if t["take_id"] == tid)["voicecheck"]
            vc.update({"pass": None, "passed": False, "failures": [], "accepted": {"reason": "heard", "failures": ["tail"]}})
        self.edit_manifest(job_id, accept)
        rec = Record.load(self.root)
        self.assertEqual(cli._quality_state(rec, cli._find(rec, job_id))["voicecheck"]["failed"], [])

    def test_redo_job_takes_replace_the_old_ones_in_the_voicecheck(self):
        """A redo job's take (same take id) is what the gate reads: its voicecheck, not the failed original's."""
        rec, job, job_id, man = self.v2()
        tid = man["takes"][0]["take_id"]
        old = json.loads(json.dumps(man))
        next(t for t in old["takes"] if t["take_id"] == tid)["voicecheck"] = {"pass": False, "failures": ["tail"]}
        new = {"takes": [next(t for t in man["takes"] if t["take_id"] == tid)]}
        self.assertEqual(jobunits.voicecheck_state([old])["failed"][0]["take_id"], tid)
        self.assertEqual(jobunits.voicecheck_state([old, new])["failed"], [])


class SceneVoiceElevenTest(_Gate):
    def test_scene_voice_accepts_an_eleven_job(self):
        rec, job, job_id, man = self.v2()
        code, out = self.scene_voice(job_id)    # the owner has not approved yet
        self.assertEqual(code, 2, out)
        self.assertIn("owner's record", out)
        self.assertNotIn("Parler", out)
        digest = self.approve(job_id)
        self.v2_file(job_id, digest)
        code, out = self.scene_voice(job_id)
        self.assertEqual(code, 0, out)
        self.assertIn(digest[:12], out)
        self.assertNotIn("Parler", out)
        voice = self.root / "film" / "film-01" / "voice"
        plan = json.loads((self.root / "plan.json").read_text())
        for sc in plan["plan"]["films"][0]["scenes"]:
            self.assertTrue((voice / f"{sc['scene_id']}.wav").is_file())
            m = json.loads((voice / f"{sc['scene_id']}.scene-voice.json").read_text())
            self.assertEqual((m["job_id"], m["takes_set_sha256"]), (job_id, digest))
        self.assertEqual(man["engine"], "elevenlabs")
        rec = Record.load(self.root)
        pv = cli._approved_voice(rec, self.root, "film-01")
        self.assertEqual((pv["job_id"], pv["ok"], pv["engine"]), (job_id, True, "elevenlabs"))
        self.assertIs(cli._parler_voice, cli._approved_voice)
        self.assertEqual(cli._scene_voice_argv(rec, self.root, 1, "film-01")[:2], ["scene-voice", job_id])

    def test_refusals_one_to_six_hold_for_an_eleven_job(self):
        rec, job, job_id, man = self.v2()
        gate = lambda: cli._approved_take_set(Record.load(self.root), job_id, 1)

        def refused():
            with self.assertRaises(cli.Stop) as e:
                gate()
            return e.exception
        e = refused()   # no owner record
        self.assertIn("docs/OWNER_TASKS.md", str(e))
        digest = self.approve(job_id, line=False)
        self.assertIn(digest[:12], str(refused()))   # no line naming it
        self.approve(job_id)
        # 5 (approval file): names other takes than the current ones
        apath = self.v2_file(job_id, "f" * 64)
        e = refused()
        self.assertIn("narration-only-approval.json", str(e))
        self.v2_file(job_id, digest)
        self.assertEqual(gate()["digest"], digest)
        # 2/3 (score): below the gate, then stale
        def low(data):
            ev = [e_ for e_ in data["events"] if (e_["stage"], e_["result"]) == ("quality", "scored")][-1]
            ev["detail"]["score"] = 79.0
        path = self.root / "record.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        low(data)
        path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        e = refused()
        self.assertEqual(e.code, 5)
        self.assertIn("79.0", str(e))
        self.assertIn(f"{cli.PROG} score {job_id}", e.next_action)
        self.assertNotIn("--redo", e.next_action)   # no Parler redo builder for an ElevenLabs job
        data = json.loads(path.read_text(encoding="utf-8"))
        for e_ in data["events"]:
            if (e_["stage"], e_["result"]) == ("quality", "scored"):
                e_["detail"]["score"] = 100.0
        path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        wav = sorted((self.root / "narration" / job_id).glob("*.wav"))[0]
        wav.write_bytes(wav.read_bytes()[:-200] + b"\0" * 200)
        e = refused()
        self.assertIn("stale", str(e))
        # 1: only the film's current narration
        e = None
        try:
            cli._approved_take_set(Record.load(self.root), "narration-nope", 1)
        except cli.Stop as ex:
            e = ex
        self.assertIn("current narration", str(e))

    def test_scene_voice_accept_score_is_the_owners_exact_score_only(self):
        """Owner amendment, 4 Dec 2026: scene-voice honours --accept-score for the exact current score of these takes,
        records it for film-estimate, and never waives a failed voicecheck."""
        rec, job, job_id, man = self.v2()
        digest = self.approve(job_id)
        self.v2_file(job_id, digest)
        path = self.root / "record.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        for e_ in data["events"]:
            if (e_["stage"], e_["result"]) == ("quality", "scored"):
                e_["detail"]["score"] = 79.0
        path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        gate = lambda **kw: cli._approved_take_set(Record.load(self.root), job_id, 1, **kw)
        with self.assertRaises(cli.Stop) as e:
            gate()
        self.assertEqual(e.exception.code, 5)
        self.assertIn("--accept-score 79.0", e.exception.next_action)
        with self.assertRaises(cli.Stop) as e:
            gate(accept_score=78.0)          # not the current score
        self.assertIn("is not the current score", str(e.exception))
        self.assertEqual(gate(accept_score=79.0)["digest"], digest)
        ev = [x for x in Record.load(self.root).data["events"]
              if (x["stage"], x["result"]) == ("quality", "accepted")][-1]["detail"]
        self.assertEqual((ev["command"], ev["score"], ev["takes_set_sha256"]), ("scene-voice film-01", 79.0, digest))
        self.assertEqual(gate()["digest"], digest)   # film-estimate reads the recorded acceptance, no flag
        # other takes than the accepted ones: the acceptance does not carry over
        wav = sorted((self.root / "narration" / job_id).glob("*.wav"))[0]
        wav.write_bytes(wav.read_bytes()[:-200] + b"\0" * 200)
        with self.assertRaises(cli.Stop):
            gate()

    def test_eleven_job_needs_the_v2_approval_with_a_full_listen(self):
        """I2 (review of Tasks 3-4; design §10): an ElevenLabs job is cut only on the owner's v2 approval file with
        listened_in_full true naming this job and the full digest; an OWNER_TASKS line alone, a v1 file or a v2
        file without the full listen is refused and nothing is cut."""
        from eav import narration_bundle
        rec, job, job_id, man = self.v2()
        digest = self.approve(job_id)   # the owner's line, no approval file
        voice = self.root / "film" / "film-01" / "voice"

        def refused(why, names_v2=True):
            code, out = self.scene_voice(job_id)
            self.assertEqual(code, 2, out)
            self.assertIn(why, out)
            if names_v2:
                self.assertIn(narration_bundle.APPROVAL_SCHEMA_V2, out)
            self.assertEqual(list(voice.glob("*.wav")), [])
        refused("missing or unreadable")
        self.v2_file(job_id, digest, schema=narration_bundle.APPROVAL_SCHEMA)
        refused("schema")
        self.v2_file(job_id, digest, listened=False)
        refused("listened_in_full")
        self.v2_file(job_id, digest, owner_listen={"file_sha256": "a" * 64})
        refused("listened_in_full")
        self.v2_file(job_id, digest, owner_listen={"listened_in_full": "true"})
        refused("listened_in_full")
        self.v2_file(job_id, digest[:12])
        refused("narration-only-approval.json names", names_v2=False)   # a prefix is not the full digest
        self.v2_file(job_id, digest)
        code, out = self.scene_voice(job_id)
        self.assertEqual(code, 0, out)

    def test_withdrawn_eleven_job_is_never_approved(self):
        rec, job, job_id, man = self.v2()
        digest = self.approve(job_id, extra=f'    - "Withdraw them":\n      - withdrawn: {job_id} (selfish-giant)\n')
        self.v2_file(job_id, digest)   # a complete v2 approval does not undo the withdrawal
        ap = cli._owner_approval(self.root, job_id, digest)
        self.assertTrue(ap["withdrawn"])
        self.assertFalse(ap["ok"])
        code, out = self.scene_voice(job_id)
        self.assertEqual(code, 2, out)
        self.assertIn("withdrawn", out)
        self.assertIsNone(cli._approved_voice(Record.load(self.root), self.root, "film-01"))

    def test_score_flagged_truncation_needs_accept_qc_like_parler(self):
        rec, job, job_id, man = self.v2()
        key = man["units"][2]["unit_key"]
        wav = self.root / "narration" / job_id / f"{key}.wav"
        tei.write_wav(wav, np.zeros(tei.RATE) + 1e-5)   # a silent take: "no speech"
        code, out = run("score", job_id, "--root", self.root)
        self.assertEqual(code, 0, out)
        self.approve(job_id)
        code, out = self.scene_voice(job_id)
        # either the score fell below the gate (5) or the truncation gate holds the unit: never built unheard
        self.assertEqual(code, 5, out)
        self.assertEqual(list((self.root / "film" / "film-01" / "voice").glob("*.wav")), [])


class RedoAndTextTest(_Gate):
    def damage(self, job_id, key, gap_s):
        """Unit `key` of the job with a gap_s silence inside it."""
        wav = self.root / "narration" / job_id / f"{key}.wav"
        a = tei._voiced(2.0, 190.0, 1)
        b = tei._voiced(2.0, 190.0, 2)
        quiet = tei._floor(int(gap_s * tei.RATE), 3)
        tei.write_wav(wav, np.concatenate([tei._floor(int(0.1 * tei.RATE), 4), a, quiet, b,
                                           tei._floor(int(0.1 * tei.RATE), 5)]))

    def _capped_result(self, rounds):
        """The v2 job with one dropout line given `rounds` imported redo rounds, scored as the gate scores it."""
        rec, job, job_id, man = self.v2()
        unit = [u for u in man["units"] if len(u["segments"]) == 1 and len(u["text"].split()) > 3][-1]
        self.damage(job_id, unit["unit_key"], 3.2)
        code, out = run("score", job_id, "--root", self.root)
        self.assertEqual(code, 0, out)
        rec = Record.load(self.root)
        for i in range(rounds):
            rec.event("narration", "unit_replaced", {"source_job_id": job_id, "unit_key": unit["unit_key"],
                                                     "job_id": f"{job_id}-u{i + 1}"})
        job = cli._find(rec, job_id)
        result = quality.apply_redo_history(
            json.loads((self.root / "quality" / f"{job_id}.json").read_text()),
            *cli._redo_history(rec, job), **cli._redo_cap(job))
        return rec, job, unit["unit_key"], {f["unit_key"]: f for f in result["flagged"]}, result

    def test_line_at_three_takes_is_a_listen_line_not_redo(self):
        """Two redo rounds are three takes: eleven reserve --redo refuses a fourth, so score says listen."""
        rec, job, key, flagged, result = self._capped_result(eleven.MAX_ROUND - 1)
        self.assertEqual(flagged[key]["redo_rounds"], 2)
        self.assertEqual(flagged[key]["action"], "listen")
        self.assertEqual(flagged[key]["reason"], "take cap reached (3 takes): an independent review decides")
        self.assertNotIn(key, quality.redo_keys(result))

    def test_line_at_two_takes_is_still_redo(self):
        rec, job, key, flagged, result = self._capped_result(eleven.MAX_ROUND - 2)
        self.assertEqual(flagged[key]["action"], "redo")
        self.assertNotIn("reason", flagged[key])
        self.assertIn(key, quality.redo_keys(result))
        self.assertEqual(len(cli._redo_commands(rec, job, result)), 1)

    def test_redo_commands_skip_capped_lines(self):
        """Even a stale file that still says redo gives no command for a line at the take cap."""
        rec, job, key, flagged, result = self._capped_result(eleven.MAX_ROUND - 1)
        stale = json.loads(json.dumps(result))
        for f in stale["flagged"]:
            if f["unit_key"] == key:
                f["action"] = "redo"
                f.pop("reason", None)
        self.assertEqual(cli._redo_commands(rec, job, stale), [])

    def test_redo_command_is_an_eleven_redo_not_redo_units(self):
        rec, job, job_id, man = self.v2()
        unit = [u for u in man["units"] if len(u["segments"]) == 1 and len(u["text"].split()) > 3][-1]
        tid = unit["segments"][0]["take_id"]
        self.damage(job_id, unit["unit_key"], 3.2)   # an untagged 3.2 s silence: over ElevenLabs' 2.5 s
        code, out = run("score", job_id, "--root", self.root)
        self.assertEqual(code, 0, out)
        self.assertIn("dropout: 3.", out)
        rec = Record.load(self.root)
        job = cli._find(rec, job_id)
        result = json.loads((self.root / "quality" / f"{job_id}.json").read_text())
        flagged = {f["unit_key"]: f for f in result["flagged"]}
        self.assertEqual(flagged[unit["unit_key"]]["action"], "redo")
        cmds = cli._redo_commands(rec, job, result)
        self.assertEqual(len(cmds), 1)
        self.assertIn(f"eleven reserve", cmds[0])
        self.assertIn(f"--redo {tid}=owner:score-", cmds[0])
        self.assertIn("dropout", cmds[0])
        self.assertIn(f"--redo-of {job_id}", cmds[0])
        self.assertIn("import-take film-01", cmds[0])
        self.assertNotIn("--redo-units", cmds[0])
        self.assertEqual(cli._redo_specs(rec, job, result), [])
        # score --redo is a Parler builder: it refuses and names the ElevenLabs route
        code, out = run("score", job_id, "--root", self.root, "--redo")
        self.assertIn("below 80", out)
        self.assertIn("to redo: " + cmds[0], out)   # the score names the ElevenLabs redo with the flagged lines
        self.assertEqual(code, 2, out)
        self.assertIn(f"--redo {tid}=owner:score-dropout", out)
        self.assertIn("builds Parler narration jobs", out)
        self.assertNotIn("--redo-units", out.split("Next:")[-1])

    def test_tagged_pause_raises_the_limit(self):
        """A [long pause] inside a unit's words in its take script lets a 3.2 s silence stand (4.0 s at a tagged
        pause); the same silence in an untagged unit is a dropout."""
        rec, job, job_id, man = self.v2()
        units = [u for u in man["units"] if len(u["segments"]) == 1 and len(u["text"].split()) > 3]
        tagged, plain = units[0], units[-1]
        t = next(t for t in man["takes"] if t["take_id"] == tagged["segments"][0]["take_id"])
        path = self.root / t["script"]
        script = path.read_text(encoding="utf-8")
        words = tagged["text"].split()
        self.assertIn(" ".join(words[:2]), script)
        path.write_text(script.replace(" ".join(words[:2]), f"{words[0]} [long pause] {words[1]}", 1),
                        encoding="utf-8")
        rec = Record.load(self.root)
        job = cli._find(rec, job_id)
        pauses = cli._pause_units(rec, job)
        self.assertIn(tagged["unit_key"], pauses)
        self.assertNotIn(plain["unit_key"], pauses)
        self.damage(job_id, tagged["unit_key"], 3.2)
        self.damage(job_id, plain["unit_key"], 3.2)
        self.damage(job_id, "f01s001-001", 3.2)   # the heading unit ("The Garden"): the longer limit too
        code, out = run("score", job_id, "--root", self.root)
        self.assertEqual(code, 0, out)
        result = json.loads((self.root / "quality" / f"{job_id}.json").read_text())
        flagged = {f["unit_key"]: [x["category"] for x in f["flags"]] for f in result["flagged"]}
        self.assertNotIn("dropout", flagged.get(tagged["unit_key"], []))
        self.assertIn("dropout", flagged[plain["unit_key"]])
        self.assertNotIn("dropout", flagged.get("f01s001-001", []))

    def test_heading_unit_may_hold_the_longer_silence(self):
        rows = {"a-001": {"text": "The Garden"}, "a-002": {"text": "Every afternoon the children played."}}
        self.assertEqual(jobunits.pause_units([], self.root, rows, headings=["The Garden"]), {"a-001"})

    def test_pause_tag_between_units_is_not_inner(self):
        d = Path(self.enterContext(tempfile.TemporaryDirectory()))
        (d / "s.txt").write_text("One two three. [long pause] Four five six. Seven [pause] eight nine.",
                                 encoding="utf-8")
        manifest = {"schema": jobunits.V2, "units": [
            {"unit_key": "u1", "segments": [{"text": "One two three."}]},
            {"unit_key": "u2", "segments": [{"text": "Four five six."}]},
            {"unit_key": "u3", "segments": [{"text": "Seven eight nine."}]}],
            "takes": [{"script": "s.txt", "spans": [{"unit_key": k, "segment": 0} for k in ("u1", "u2", "u3")]}]}
        self.assertEqual(jobunits.pause_units([manifest], d, {}), {"u3"})   # u1|u2 is a seam, [pause] is inside u3
        (d / "s.txt").write_text("One two three. Four five six. Seven eight nine. Extra.", encoding="utf-8")
        self.assertEqual(jobunits.pause_units([manifest], d, {}), set())   # script does not spell the units: strict

    def test_v1_rows_without_text_are_not_scored(self):
        v1 = self.v1_job()
        with mock.patch.object(cli, "_unit_texts", return_value={}):
            code, out = run("score", v1, "--root", self.root)
        self.assertEqual(code, 2, out)
        self.assertIn("no text", out)
        self.assertIn("plan.json", out)
        self.assertFalse((self.root / "quality" / f"{v1}.json").exists())

    def v1_job(self):
        """A take manifest v1 job (one take per scene) of the title: returns its job id."""
        v1s, v1a = self.d / "v1-scripts", self.d / "v1-audio"
        v1s.mkdir()
        v1a.mkdir()
        plan = json.loads((self.root / "plan.json").read_text())
        for i, sc in enumerate(plan["plan"]["films"][0]["scenes"]):
            us = cli.voice_units(sc, {"description": ""}, None, "en", cli.CONTINUOUS)
            (v1s / f"{sc['scene_id']}.txt").write_text(" ".join(u["text"] for u in us) + "\n", encoding="utf-8")
            parts = [tei._floor(int(0.12 * tei.RATE), i)]
            for j, u in enumerate(us):
                if j:
                    parts.append(tei._floor(int(0.35 * tei.RATE), 40 + j))
                parts.append(tei._voiced(len(u["text"]) / tei.CPS, tei.FREQ["narrator"], 50 + j))
            tei.write_wav(v1a / f"{sc['scene_id']}.wav", np.concatenate(parts + [tei._floor(int(0.12 * tei.RATE), 9)]))
        code, out = run("import-take", "film-01", "--root", self.root, "--scripts", v1s, "--audio", v1a,
                        "--engine", "elevenlabs", "--model", "eleven_v3", "--voice-id", tei.SAKSHI, "--voice-name",
                        "Sakshi", "--credits", 100)
        self.assertEqual(code, 0, out)
        return cli._latest_job(Record.load(self.root), "narration", "film-01")["job_id"]

    def test_score_v1_job_runs_and_gates(self):
        """A v1 ElevenLabs job (bicharak's 0bca7520 is one) is gated like a v2 one: its rows take their text from the
        plan, it is scored with the ElevenLabs limits and held by the gate; it has no per-take voicecheck and no redo."""
        v1 = self.v1_job()
        rec = Record.load(self.root)
        job = cli._find(rec, v1)
        self.assertTrue(cli._gated(rec, job))
        self.assertEqual(cli._engine(job), "elevenlabs")
        st = cli._quality_state(rec, job)
        self.assertFalse(st["fresh"])   # the v1 import does not score it either: eav score does
        self.assertEqual(st["voicecheck"]["takes"], 0)
        code, out = run("score", v1, "--root", self.root)
        self.assertEqual(code, 0, out)
        rec = Record.load(self.root)
        self.assertTrue(cli._quality_state(rec, job)["fresh"])
        self.assertIn("voicecheck: none on record", out)
        result = json.loads((self.root / "quality" / f"{v1}.json").read_text())
        rows, _ = cli._job_units(rec, job)
        self.assertEqual(result["lines"], len(rows))
        self.assertEqual(cli._redo_commands(rec, job, {"flagged": [
            {"unit_key": next(iter(rows)), "action": "redo", "flags": [{"category": "dropout", "detail": ""}]}]}), [])
        # a v1 job is held by the owner's approval as well
        digest = cli._quality_state(rec, job, actual=True)["digest"]
        with self.assertRaises(cli.Stop) as e:
            cli._approved_take_set(rec, v1, 1)
        self.assertIn("owner", str(e.exception))
        self.assertTrue(digest)


class RealBicharakTest(unittest.TestCase):
    """The real 0bca7520 (production/ is only read: a temp root with a copy of the record and the plan and a link to
    its WAVs; nothing is written under production/)."""

    def test_score_bicharak_v1_runs(self):
        src = tei.BICHARAK
        job_id = tei.V1_JOB
        if not (src / "jobs" / job_id / "take-manifest.json").is_file() or not (src / "narration" / job_id).is_dir():
            self.skipTest("the bicharak production root is not in this checkout")
        tmp = tempfile.TemporaryDirectory(prefix="eav-bicharak-score-")
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name) / "bicharak"
        (root / "jobs").mkdir(parents=True)
        (root / "narration").mkdir()
        for name in ("record.json", "plan.json", "source.json"):
            shutil.copy(src / name, root / name)
        shutil.copytree(src / "jobs" / job_id, root / "jobs" / job_id, ignore=shutil.ignore_patterns("takes"))
        (root / "narration" / job_id).symlink_to(src / "narration" / job_id, target_is_directory=True)
        before = (src / "record.json").read_bytes()
        code, out = run("score", job_id, "--root", root)
        self.assertEqual(code, 0, out)
        self.assertEqual((src / "record.json").read_bytes(), before)
        self.assertFalse((src / "quality" / f"{job_id}.json").exists())
        self.assertIn("raw takes", out)
        self.assertIn("voicecheck: none on record", out)
        doc = json.loads((root / "quality" / f"{job_id}.json").read_text())
        self.assertEqual(doc["lines"], 108)
        self.assertEqual(len(doc["takes_sha256"]), 108)
        self.assertFalse(doc["expressive"])
        rec = Record.load(root)
        st = cli._quality_state(rec, cli._find(rec, job_id), actual=True)
        self.assertTrue(st["fresh"])
        self.assertEqual(st["score"], doc["score"])


if __name__ == "__main__":
    unittest.main()
