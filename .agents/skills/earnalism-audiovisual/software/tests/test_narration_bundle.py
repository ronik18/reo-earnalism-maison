"""bundle-audio --narration-only (owner decision 29 Nov 2026): owner-approved narration goes on
Listen without films, qc or a score bed. Only the film/qc precondition is waived: the narration
score gate (fresh, >= 80, on the actual takes), the exact-takes approval, the suspect-truncation
gate and the exact-text check all stay; --accept-score and a score bed are refused."""
import hashlib
import json
import shutil
import subprocess
import unittest
from pathlib import Path
from unittest import mock

from eav import cli, mix, narration_bundle, quality
from eav.record import Record
from tests import _media as media
from tests import test_eleven_import as tei
from tests import test_quality
from tests.test_cli import run


class NarrationOnlyTests(unittest.TestCase):
    setUp = test_quality.GateTests.setUp
    init_and_plan = test_quality.GateTests.init_and_plan
    cast_doc = test_quality.GateTests.cast_doc
    write_cast = test_quality.GateTests.write_cast
    job_json = test_quality.GateTests.job_json
    build = test_quality.GateTests.build
    fake_outputs = test_quality.GateTests.fake_outputs
    imported = test_quality.GateTests.imported

    # ---------------------------------------------------------------- helpers
    def scored(self):
        """The latest quality/scored event of narration-x1."""
        return [e["detail"] for e in Record.load(self.root).data["events"]
                if e["stage"] == "quality" and e["result"] == "scored"][-1]

    def approve(self, digest=None, score=None, line=True):
        """Write maison/narration-only-approval.json for narration-x1 and the owner's record
        (docs/OWNER_TASKS.md above the root) with, unless line=False, the job id and prefix."""
        d = self.scored()
        digest = d["takes_set_sha256"] if digest is None else digest
        score = d["score"] if score is None else score
        doc = {"schema": narration_bundle.APPROVAL_SCHEMA, "edition_slug": Record.load(self.root).data["title_slug"],
               "jobs": [{"job_id": "narration-x1", "takes_set_sha256": digest, "score": score}],
               "narration_approval": {"quote": "Approve all", "recorded_in": "docs/OWNER_TASKS.md"},
               "release_decision": {"quote": "Go with second", "option": "bundle-audio has a narration-only "
                                    "mode, without the background music, so Listen could go out sooner; "
                                    "that changes the order the toolkit enforces",
                                    "recorded_in": "docs/OWNER_TASKS.md"},
               "by": "owner (Earnalism)", "at": "2026-11-29"}
        path = self.root / "maison" / narration_bundle.APPROVAL_FILE
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
        owner = self.d / "docs" / "OWNER_TASKS.md"
        owner.parent.mkdir(parents=True, exist_ok=True)
        owner.write_text("# Owner tasks\n\n"
                         + (f"- Approve all: narration-x1 takes {digest[:12]} (score {score})\n" if line
                            else "- Approve all: the narrations\n"), encoding="utf-8")
        return path

    def bundle(self, *extra):
        return run("bundle-audio", "--root", self.root, "--out", self.d / "b", "--narration-only", *extra)

    def no_film_events(self):
        stages = {e["stage"] for e in Record.load(self.root).data["events"]}
        self.assertFalse(stages & {"film", "qc"})

    # ---------------------------------------------------------------- tests
    def test_builds_without_films_or_qc(self):
        self.imported()
        self.no_film_events()
        path = self.approve()
        digest = self.scored()["takes_set_sha256"]
        code, out = self.bundle()
        self.assertEqual(code, 0, out)
        b = self.d / "b"
        self.assertTrue((b / "unit-001.mp3").is_file())
        self.assertTrue((b / "timing.json").is_file())
        self.assertEqual(sorted(p.name for p in b.iterdir()),
                         sorted(["timing.json"] + [p.name for p in b.glob("unit-*.mp3")]))
        prov = json.loads((b / "timing.json").read_text())["provenance"]["units"]
        for u in prov.values():
            self.assertEqual(u["mastered_with"], "eav.mix.master")
            self.assertIsNone(u["score_sha256"])
        draft_path = self.root / "maison" / cli.EVIDENCE_DRAFT
        draft = json.loads(draft_path.read_text())
        self.assertIs(draft["dry_narration"], True)
        self.assertIsNone(draft["music"])
        self.assertIsNone(draft["owner_approval"])
        rel = draft["narration_only_release"]
        self.assertEqual(rel["approval_file"], "maison/narration-only-approval.json")
        self.assertEqual(rel["approval_sha256"], hashlib.sha256(path.read_bytes()).hexdigest())
        self.assertEqual(rel["jobs"][0]["job_id"], "narration-x1")
        self.assertEqual(rel["jobs"][0]["takes_set_sha256"], digest)
        self.assertIs(rel["films_required"], False)
        self.assertIsNone(rel["score_bed"])
        self.assertEqual(rel["decision"], "Go with second")
        rec = Record.load(self.root)
        art = [a for a in rec.data["artifacts"] if a["kind"] == "evidence_draft"][-1]
        self.assertIs(art["meta"]["narration_only"], True)
        self.assertEqual(art["sha256"], hashlib.sha256(draft_path.read_bytes()).hexdigest())
        ev = rec.data["events"][-1]
        self.assertEqual((ev["stage"], ev["result"]), ("bundle_audio", "narration_only"))
        self.assertEqual(ev["detail"]["approval_sha256"], rel["approval_sha256"])
        self.assertEqual(ev["detail"]["audio_sha256"], draft["audio_sha256"])
        self.assertEqual(ev["detail"]["jobs"], rel["jobs"])
        self.assertEqual(ev["detail"]["suspect_truncated"], [])
        self.assertIn("Maison audio:", out)
        self.no_film_events()

    def test_audio_draft_names_narration_digest(self):
        self.imported()
        self.approve()
        digest = self.scored()["takes_set_sha256"]
        code, out = self.bundle()
        self.assertEqual(code, 0, out)
        draft = json.loads((self.root / "maison" / cli.EVIDENCE_DRAFT).read_text())
        self.assertEqual(draft["narration"], {"job_id": "narration-x1", "takes_set_sha256": digest})

    def test_bundle_audio_refuses_conflicting_narration(self):
        self.imported()
        self.approve()
        digest = self.scored()["takes_set_sha256"]
        path = self.root / "maison" / cli.EVIDENCE_DRAFT
        path.parent.mkdir(parents=True, exist_ok=True)
        for other in ({"job_id": "narration-old", "takes_set_sha256": digest},
                      {"job_id": "narration-x1", "takes_set_sha256": "f" * 64}):
            with self.subTest(other=other):
                before = json.dumps({"narration": other, "note": 1})
                path.write_text(before, encoding="utf-8")
                code, out = self.bundle()
                self.assertEqual(code, 2, out)
                self.assertIn(other["job_id"], out)
                self.assertIn("narration-x1", out)
                self.assertEqual(path.read_text(), before)   # the draft is untouched
                self.assertFalse((self.d / "b").exists())
        # the same narration is no conflict: it is rewritten with the other keys kept
        path.write_text(json.dumps({"narration": {"job_id": "narration-x1", "takes_set_sha256": digest},
                                    "note": 1}), encoding="utf-8")
        code, out = self.bundle()
        self.assertEqual(code, 0, out)
        draft = json.loads(path.read_text())
        self.assertEqual(draft["note"], 1)
        self.assertEqual(draft["narration"], {"job_id": "narration-x1", "takes_set_sha256": digest})

    def test_refuses_without_approval_file(self):
        self.imported()
        code, out = self.bundle()
        self.assertEqual(code, 2, out)
        self.assertIn("maison/narration-only-approval.json", out)
        self.assertFalse((self.d / "b").exists())

    def test_refuses_approval_of_other_takes(self):
        self.imported()
        self.approve(digest="0" * 64)
        code, out = self.bundle()
        self.assertEqual(code, 2, out)
        self.assertIn("takes_set_sha256", out)
        self.assertFalse((self.d / "b").exists())
        # a prefix of the right digest is not the full digest
        self.approve(digest=self.scored()["takes_set_sha256"][:12])
        self.assertEqual(self.bundle()[0], 2)
        self.approve()
        wav = self.root / "narration" / "narration-x1" / sorted(
            p.name for p in (self.root / "narration" / "narration-x1").glob("*.wav"))[0]
        wav.write_bytes(wav.read_bytes()[:-200] + b"\0" * 200)
        code, out = self.bundle()
        self.assertEqual(code, 2, out)
        self.assertIn("other takes than the current ones", out)
        self.assertFalse((self.d / "b").exists())

    def test_refuses_wrong_score_slug_or_jobs(self):
        self.imported()
        path = self.approve(score=self.scored()["score"] - 1)
        self.assertEqual(self.bundle()[0], 2)
        for change in (lambda d: d.update(edition_slug="another"),
                       lambda d: d.update(schema="x"),
                       lambda d: d["jobs"].append(dict(d["jobs"][0], job_id="narration-x2")),
                       lambda d: d.update(jobs=[])):
            path = self.approve()
            doc = json.loads(path.read_text())
            change(doc)
            path.write_text(json.dumps(doc), encoding="utf-8")
            code, out = self.bundle()
            self.assertEqual(code, 2, out)
            self.assertFalse((self.d / "b").exists())

    def test_refuses_prefix_missing_from_owner_record(self):
        self.imported()
        self.approve(line=False)
        code, out = self.bundle()
        self.assertEqual(code, 2, out)
        self.assertIn("docs/OWNER_TASKS.md", out)
        self.assertFalse((self.d / "b").exists())

    def test_score_below_gate_refused_even_when_approved(self):
        keys, _ = self.imported(score_on_import=False)
        with mock.patch.object(quality, "score_narration",
                               side_effect=lambda *a, **k: test_quality.low_result(keys)):
            self.assertEqual(run("score", "narration-x1", "--root", self.root)[0], 0)
        self.approve()
        code, out = self.bundle()
        self.assertEqual(code, 5, out)
        self.assertIn("below 80", out)
        self.assertFalse((self.d / "b").exists())
        code, out = self.bundle("--accept-score", "62.5")
        self.assertEqual(code, 2, out)
        self.assertIn("no accepted score", out)
        self.assertEqual([e for e in Record.load(self.root).data["events"]
                          if e["stage"] == "quality" and e["result"] == "accepted"], [])

    def test_refuses_unscored_takes(self):
        self.imported(score_on_import=False)
        code, out = self.bundle()
        self.assertEqual(code, 2, out)
        self.assertIn("score narration-x1", out)

    def test_refuses_score_bed_options(self):
        self.imported()
        self.approve()
        for extra in (("--score-dir", self.d / "x"), ("--score-route", "vcsl")):
            code, out = self.bundle(*extra)
            self.assertEqual(code, 2, out)
            self.assertIn("no score bed", out)
            self.assertFalse((self.d / "b").exists())

    def test_refuses_a_non_empty_out(self):
        self.imported()
        self.approve()
        (self.d / "b").mkdir()
        (self.d / "b" / "x").write_text("x")
        code, out = self.bundle()
        self.assertEqual(code, 2, out)
        self.assertIn("not empty", out)

    def test_suspect_truncated_still_needs_accept_qc(self):
        units, _, job, _ = self.build()
        folder = self.fake_outputs("narration-x1")
        # one plain (single-voice) unit of >= 40 characters came back far too fast: cut off
        row = next(u for u in job["units"] if not u.get("segments") and len(u["text"]) >= 60)
        key = row["unit_key"]
        wav = folder / f"{key}.wav"
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "sine=f=300:d=0.3:r=24000",
                        "-ac", "1", str(wav)], check=True)
        man = json.loads((folder / "manifest.json").read_text())
        man["outputs"][wav.name] = hashlib.sha256(wav.read_bytes()).hexdigest()
        (folder / "manifest.json").write_text(json.dumps(man), encoding="utf-8")
        with mock.patch.object(cli, "_import_quality"):
            code, out = run("import", "narration-x1", "--root", self.root, "--from", folder, "--units", 0.5)
        self.assertEqual(code, 0, out)
        # the signal score of such a take is below the gate; a passing score isolates the truncation gate
        keys = [u["unit_key"] for u in job["units"]]
        with mock.patch.object(quality, "score_narration",
                               side_effect=lambda *a, **k: test_quality.low_result(keys, 90.0, [])):
            self.assertEqual(run("score", "narration-x1", "--root", self.root)[0], 0)
        self.assertTrue(quality.passed(self.scored()["score"]), self.scored())
        self.approve()
        code, out = self.bundle()
        self.assertEqual(code, 5, out)
        self.assertIn("suspect_truncated", out)
        self.assertIn(f"--accept-qc {key}", out)
        self.assertFalse((self.d / "b").exists())
        code, out = self.bundle("--accept-qc", "f99s999-001")
        self.assertNotEqual(code, 0)
        self.assertIn("not narration units", out)
        self.assertFalse((self.d / "b").exists())
        code, out = self.bundle("--accept-qc", key)
        self.assertEqual(code, 0, out)
        ev = Record.load(self.root).data["events"][-1]
        self.assertEqual((ev["stage"], ev["result"]), ("bundle_audio", "narration_only"))
        self.assertEqual(ev["detail"]["qc_accepted"], [key])
        self.assertEqual([s["unit_key"] for s in ev["detail"]["suspect_truncated"]], [key])

    def score_with(self, keys, flagged):
        """Score narration-x1 at 90 (passing) with these flagged lines."""
        result = {**test_quality.low_result(keys, 90.0, []), "flagged": flagged}
        with mock.patch.object(quality, "score_narration", side_effect=lambda *a, **k: json.loads(json.dumps(result))):
            self.assertEqual(run("score", "narration-x1", "--root", self.root)[0], 0)
        self.assertTrue(quality.passed(self.scored()["score"]), self.scored())

    def test_score_flagged_silent_or_cut_off_line_needs_accept_qc(self):
        keys, _ = self.imported(score_on_import=False)
        silent, other = keys[0], keys[1]
        self.score_with(keys, [
            {"unit_key": silent, "voice": "Arnav", "chars": 50, "rate": 0.0, "action": "redo",
             "flags": [{"category": "truncation", "detail": "no speech"}]},
            {"unit_key": other, "voice": "Arnav", "chars": 50, "rate": 6.1, "action": "redo",
             "flags": [{"category": "pacing", "detail": "dragging or extra sound: 6.1 chars/s vs 12.0"}]}])
        self.approve()
        code, out = self.bundle()
        self.assertEqual(code, 5, out)
        self.assertIn("QC failure", out)
        self.assertIn(silent, out)
        self.assertNotIn(other, out.split("QC failure", 1)[1])   # a pacing flag alone is not refused here
        self.assertIn(f"--accept-qc {silent}", out)
        self.assertFalse((self.d / "b").exists())
        code, out = self.bundle("--accept-qc", other)   # accepting another unit does not cover it
        self.assertNotEqual(code, 0, out)
        self.assertFalse((self.d / "b").exists())
        code, out = self.bundle("--accept-qc", silent)
        self.assertEqual(code, 0, out)
        ev = Record.load(self.root).data["events"][-1]
        self.assertEqual((ev["stage"], ev["result"]), ("bundle_audio", "narration_only"))
        self.assertEqual(ev["detail"]["qc_accepted"], [silent])
        self.assertEqual(ev["detail"]["score_truncated"], [silent])

    def test_plain_dry_still_needs_films(self):
        self.imported()
        self.approve()
        code, out = run("bundle-audio", "--root", self.root, "--out", self.d / "b", "--dry")
        self.assertNotEqual(code, 0, out)
        self.assertIn("qc", out)
        self.assertFalse((self.d / "b").exists())


if __name__ == "__main__":
    unittest.main()


class V2ApprovalTests(tei._Title):
    """ElevenLabs plan Task 4: approval v2 (ElevenLabs engine, score bed, frames, the owner's full listen) and the
    before-film audiobook with its score. A v1 approval (a Parler title) still builds as before (NarrationOnlyTests)."""

    def setUp(self):
        super().setUp()
        self.out, self.b = self.d / "review", self.d / "b"
        self.job_id = self.man = None

    # ---------------------------------------------------------------- helpers
    def prepared(self, score=True):
        """The imported v2 job (frames included), scored, the owner's record naming it."""
        rec, self.job_id, self.man = self.imported()
        if score:
            code, out = tei.run("score", self.job_id, "--root", self.root)
            self.assertEqual(code, 0, out)
        return self

    def state(self):
        rec = Record.load(self.root)
        return cli._quality_state(rec, cli._find(rec, self.job_id), actual=True)

    def scores(self):
        d = self.d / "scores"
        if not d.exists():
            d.mkdir()
            for u in ("u-1", "u-2"):
                media.noise_wav(d / f"{u}.wav", 40)   # as long as the chapter: no bed loops (I3)
        return d

    def bundle(self, *argv):
        # the fixture speech is a few seconds with no loudness range: the 4-8 LU gate is tested in test_mix
        with mock.patch.object(mix, "LRA_LU", (0.0, 60.0)):
            return tei.run("bundle-audio", "--root", self.root, *argv)

    def review(self, *extra, out=None):
        return self.bundle("--review", "--out", out or self.out, *extra)

    def score_flags(self):
        return ("--score-dir", self.scores(), "--score-route", "vcsl")

    def review_hash(self, *extra):
        code, out = self.review(*(extra or self.score_flags()))
        self.assertEqual(code, 0, out)
        return json.loads((self.out / "review.json").read_text())["file_sha256"]

    def owner_line(self, extra=""):
        st = self.state()
        owner = self.d / "docs" / "OWNER_TASKS.md"
        owner.parent.mkdir(parents=True, exist_ok=True)
        owner.write_text(f"# Owner tasks\n\n- Approve all: {self.job_id} takes {st['digest'][:12]} (score "
                         f"{st['score']:.1f})\n" + extra, encoding="utf-8")

    def approve(self, listen_sha=None, bed=True, **over):
        """maison/narration-only-approval.json, schema v2, as the owner's approval of the current takes and mix."""
        st = self.state()
        rec = Record.load(self.root)
        voices = [e["detail"] for e in rec.data["events"] if e["result"] == "job_target"][-1]["voices"]
        doc = {"schema": narration_bundle.APPROVAL_SCHEMA_V2, "edition_slug": rec.data["title_slug"],
               "engine": "elevenlabs", "voices": voices,
               "jobs": [{"job_id": self.job_id, "takes_set_sha256": st["digest"], "score": st["score"]}],
               "score_bed": ({"route": "vcsl", "score_sha256": {
                   u: hashlib.sha256((self.scores() / f"{u}.wav").read_bytes()).hexdigest() for u in ("u-1", "u-2")}}
                             if bed else None),
               "frames": {f["kind"]: f["audio_sha256"] for f in self.man["frames"]},
               "owner_listen": {"listened_in_full": True, "review_item": "monday-2026-12-01-selfish-giant",
                                "file_sha256": listen_sha},
               "narration_approval": {"quote": "Approve the Selfish Giant", "recorded_in": "docs/OWNER_TASKS.md"},
               "release_decision": {"quote": "Go with the score", "recorded_in": "docs/OWNER_TASKS.md"},
               "by": "owner (Earnalism)", "at": "2026-12-01"}
        for k, v in over.items():
            doc[k] = v
        path = self.root / "maison" / narration_bundle.APPROVAL_FILE
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
        self.owner_line()
        return doc

    def ready(self):
        """prepared + a review the owner listened to + the v2 approval naming its hash."""
        self.prepared()
        sha = self.review_hash()
        self.approve(listen_sha=sha)
        return sha

    def build(self, *extra, flags=True):
        return self.bundle("--narration-only", "--out", self.b, *(extra or (self.score_flags() if flags else ())))

    def draft(self):
        return json.loads((self.root / "maison" / cli.EVIDENCE_DRAFT).read_text())

    def assertNothingBuilt(self):
        self.assertFalse(self.b.exists() and any(self.b.iterdir()))
        self.assertFalse((self.root / "maison" / cli.EVIDENCE_DRAFT).exists())
        self.assertNotIn(("bundle_audio", "narration_only"),
                         [(e["stage"], e["result"]) for e in Record.load(self.root).data["events"]])

    # ---------------------------------------------------------------- tests
    def test_v2_with_score_bed_builds_audiobook(self):
        sha = self.ready()
        code, out = self.build()
        self.assertEqual(code, 0, out)
        draft = self.draft()
        self.assertIs(draft["dry_narration"], False)
        self.assertEqual(draft["music"]["route"], "vcsl")
        self.assertEqual(draft["music"]["licence"], "CC0-1.0")
        self.assertIn("throughout", draft["music"]["mix"])
        self.assertEqual(sorted(draft["music"]["score_sha256"]), ["u-1", "u-2"])
        prov = json.loads((self.b / "timing.json").read_text())["provenance"]
        self.assertEqual(prov["profile"], "audiobook")
        # the frames' hashes: the job's own spoken title, author and closing
        self.assertEqual(prov["frame_units_sha256"], {f["kind"]: f["audio_sha256"] for f in self.man["frames"]})
        for row in prov["units"].values():
            self.assertEqual(row["mastered_with"], "eav.mix.master_audiobook")
            self.assertGreaterEqual(row["bed_under_voice_lu"], 24.0)
            self.assertIsNotNone(row["score_sha256"])
        rel = draft["narration_only_release"]
        self.assertEqual(rel["approval_schema"], narration_bundle.APPROVAL_SCHEMA_V2)
        self.assertEqual(rel["score_bed"]["route"], "vcsl")
        self.assertIs(rel["score_bed"]["throughout"], True)
        self.assertIs(rel["films_required"], False)
        self.assertEqual(rel["frames_sha256"], prov["frame_units_sha256"])
        self.assertEqual(rel["owner_listen"]["file_sha256"], sha)
        narr = draft["narration"]
        self.assertEqual((narr["engine"], narr["model"], narr["job_id"]), ("elevenlabs", "eleven_v3", self.job_id))
        self.assertEqual(narr["takes_set_sha256"], self.state()["digest"])
        self.assertEqual(narr["credits"], self.man["credits"])
        self.assertEqual(narr["approval_sha256"], rel["approval_sha256"])
        ev = [e for e in Record.load(self.root).data["events"] if (e["stage"], e["result"]) == ("bundle_audio", "narration_only")][-1]
        self.assertEqual(ev["detail"]["review_sha256"], sha)
        self.assertEqual(sorted(p.name for p in self.b.iterdir()), ["timing.json", "unit-001.mp3", "unit-002.mp3"])

    def test_the_bundle_is_the_mix_the_owner_heard(self):
        """The review mix is the chapter MP3s joined: same bytes in, same file out, run after run."""
        sha = self.ready()
        code, out = self.build()
        self.assertEqual(code, 0, out)
        joined = self.d / "joined.mp3"
        narration_bundle._concat(cli, sorted(self.b.glob("unit-*.mp3")), joined)
        self.assertEqual(cli.sha256_file(joined), sha)
        self.assertEqual(cli.sha256_file(self.out / "review-mix.mp3"), sha)

    def test_v2_without_a_score_bed_is_a_dry_audiobook_with_frames(self):
        self.prepared()
        code, out = self.review()
        self.assertEqual(code, 0, out)
        sha = json.loads((self.out / "review.json").read_text())["file_sha256"]
        self.approve(listen_sha=sha, bed=False)
        code, out = self.build(flags=False)
        self.assertEqual(code, 0, out)
        draft = self.draft()
        self.assertIs(draft["dry_narration"], True)
        self.assertIsNone(draft["music"])
        self.assertIsNone(draft["narration_only_release"]["score_bed"])
        self.assertEqual(sorted(draft["narration_only_release"]["frames_sha256"]), ["author", "closing", "title"])

    def test_v2_refuses_without_full_listen(self):
        sha = self.ready()
        for bad in ({"listened_in_full": False}, {"listened_in_full": "true"}, {}):
            with self.subTest(bad=bad):
                self.approve(listen_sha=sha, owner_listen={"review_item": "m-1", "file_sha256": sha, **bad})
                code, out = self.build()
                self.assertEqual(code, 2, out)
                self.assertIn("listened_in_full", out)
                self.assertNothingBuilt()
        self.approve(listen_sha=sha, owner_listen=None)
        code, out = self.build()
        self.assertEqual(code, 2, out)
        self.assertIn("listened_in_full", out)
        self.assertNothingBuilt()

    def test_v2_refuses_a_listen_of_another_file(self):
        self.ready()
        self.approve(listen_sha="0" * 64)
        code, out = self.build()
        self.assertEqual(code, 2, out)
        self.assertIn("not the mix the owner heard in full", out)
        self.assertNothingBuilt()
        self.approve(listen_sha="not-a-hash")
        code, out = self.build()
        self.assertEqual(code, 2, out)
        self.assertIn("file_sha256", out)
        self.assertNothingBuilt()

    def test_review_writes_mix_only(self):
        self.prepared()
        before = sorted(str(p.relative_to(self.root)) for p in self.root.rglob("*") if p.is_file())
        events = len(Record.load(self.root).data["events"])
        arts = len(Record.load(self.root).data["artifacts"])
        code, out = self.review(*self.score_flags())
        self.assertEqual(code, 0, out)
        self.assertEqual(sorted(p.name for p in self.out.iterdir()), ["review-mix.mp3", "review-mix.sha256", "review.json"])
        sha = cli.sha256_file(self.out / "review-mix.mp3")
        self.assertEqual((self.out / "review-mix.sha256").read_text().split()[0], sha)
        doc = json.loads((self.out / "review.json").read_text())
        self.assertEqual((doc["schema"], doc["file_sha256"], doc["bed_throughout"]),
                         (narration_bundle.REVIEW_SCHEMA, sha, True))
        self.assertEqual(doc["jobs"][0]["job_id"], self.job_id)
        self.assertEqual([c["unit_id"] for c in doc["chapters"]], ["u-1", "u-2"])
        self.assertEqual(doc["chapters"][1]["start_s"], doc["chapters"][0]["end_s"])
        self.assertAlmostEqual(doc["duration_s"], doc["chapters"][-1]["end_s"], places=2)
        # nothing under the title's root changed: no maison/bundle, no evidence draft, no event, no artifact
        self.assertEqual(sorted(str(p.relative_to(self.root)) for p in self.root.rglob("*") if p.is_file()), before)
        rec = Record.load(self.root)
        self.assertEqual((len(rec.data["events"]), len(rec.data["artifacts"])), (events, arts))
        self.assertFalse((self.root / "maison" / cli.EVIDENCE_DRAFT).exists())
        self.assertFalse((self.root / "maison" / "bundle").exists())
        # a decodable MP3 that carries the disclosure and the title's whole audio
        probe = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration:stream=codec_name",
                                           "-of", "json", str(self.out / "review-mix.mp3")], check=True,
                                          capture_output=True, text=True).stdout)
        self.assertEqual(probe["streams"][0]["codec_name"], "mp3")
        self.assertAlmostEqual(float(probe["format"]["duration"]), doc["duration_s"], delta=0.3)

    def test_review_lists_the_voicecheck_flags_with_their_place_in_the_mix(self):
        """2 Dec 2026: pitch/brightness/join/jumps are flags on the take, and review.json shows each to the owner."""
        take = next(t for t in self.plan["takes"] if t["take_id"] == "f01s002-t02")
        self.write_take(take, freq=tei.FREQ["narrator"] * 2 ** (3 / 12))
        self.write_frame(next(f for f in self.plan["frames"] if f["take_id"] == "frame-closing"),
                         freq=tei.FREQ["narrator"] * 2 ** (-3 / 12))
        self.prepared()
        code, out = self.review(*self.score_flags())
        self.assertEqual(code, 0, out)
        doc = json.loads((self.out / "review.json").read_text())
        flags = doc["voicecheck_flags"]
        mine = [f for f in flags if f["take_id"] == "f01s002-t02"]
        self.assertEqual([f["code"] for f in mine], ["pitch_median"])
        f = mine[0]
        self.assertEqual({"take_id", "scene", "code", "t_s", "value", "unit_key", "start_s"}, set(f))
        self.assertEqual(f["scene"], "f01s002")
        self.assertTrue(f["unit_key"].startswith("f01s002-"))
        self.assertGreater(f["value"], 2.0)
        self.assertTrue(0 <= f["start_s"] <= doc["duration_s"], f)
        unit = next(c for c in doc["chapters"] if c["unit_id"] == "u-2")
        self.assertTrue(unit["start_s"] <= f["start_s"] <= unit["end_s"], (f, unit))
        closing = next(f for f in flags if f["take_id"] == "frame-closing")
        self.assertEqual((closing["frame"], closing["code"]), ("closing", "pitch_median"))
        self.assertNotIn("start_s", closing)
        self.assertEqual({f["take_id"] for f in flags}, {"f01s002-t02", "frame-closing"})

    def test_review_without_flags_has_an_empty_list(self):
        self.prepared()
        code, out = self.review(*self.score_flags())
        self.assertEqual(code, 0, out)
        self.assertEqual(json.loads((self.out / "review.json").read_text())["voicecheck_flags"], [])

    def test_review_needs_no_approval_and_is_repeatable(self):
        self.prepared()
        self.assertFalse((self.root / "maison" / narration_bundle.APPROVAL_FILE).exists())
        sha = self.review_hash()
        shutil.rmtree(self.out)
        self.assertEqual(self.review_hash(), sha)   # the same takes, score and frames give the same file
        shutil.rmtree(self.out)
        other = self.review_hash("--score-dir", self.scores(), "--score-route", "vcsl", "--frame-dir", self.frames_copy())
        self.assertEqual(other, sha)   # byte-identical frames in --frame-dir change nothing

    def frames_copy(self):
        d = self.d / "frames"
        d.mkdir(exist_ok=True)
        for f in self.man["frames"]:
            shutil.copyfile(self.root / f["audio"], d / f"{f['kind']}.wav")
        return d

    def test_review_still_holds_the_score_gate(self):
        self.prepared(score=False)
        code, out = self.review(*self.score_flags())
        self.assertEqual(code, 2, out)
        self.assertIn("quality score", out)
        self.assertFalse(self.out.exists())

    def test_review_refuses_a_film_profile_and_a_passing_accept_score(self):
        self.prepared()
        code, out = self.review("--accept-score", "70")   # the score passes: nothing to accept
        self.assertEqual(code, 2, out)
        self.assertIn("already passes", out)
        code, out = self.review("--profile", "film")
        self.assertEqual(code, 2, out)
        self.assertIn("audiobook profile", out)
        self.assertFalse(self.out.exists())

    # ---- --review --accept-score: the review mix IS the owner's listen, so the acceptance cannot come later
    def low(self, score=62.5, action="listen"):
        """prepared(score=False), then score the job below the gate: every flagged line is `action`."""
        self.prepared(score=False)
        rec = Record.load(self.root)
        rows, _ = cli._job_units(rec, cli._find(rec, self.job_id))
        res = test_quality.low_result(list(rows)[:2], score=score)
        for f in res["flagged"]:
            f["flags"] = [{"category": "truncation" if action == "redo" else "level", "detail": "x"}]
        with mock.patch.object(quality, "score_narration", side_effect=lambda *a, **k: json.loads(json.dumps(res))):
            code, out = tei.run("score", self.job_id, "--root", self.root)
        self.assertEqual(code, 0, out)
        return res

    def accepted(self):
        return [e["detail"] for e in Record.load(self.root).data["events"]
                if e["stage"] == "quality" and e["result"] == "accepted"]

    def test_review_accepts_exact_current_score(self):
        self.low()
        code, out = self.review(*self.score_flags(), "--accept-score", "62.5")
        self.assertEqual(code, 0, out)
        self.assertTrue((self.out / narration_bundle.REVIEW_MIX).is_file())
        self.assertIn("accepted by the owner", out)
        self.assertEqual(len(self.accepted()), 1)

    def test_review_accepts_when_listen_lines_are_all_listened(self):
        """The owner-listened case: listen lines present (none to redo), the exact score given: the review is written."""
        res = self.low(action="listen")
        code, out = self.review(*self.score_flags(), "--accept-score", "62.5")
        self.assertEqual(code, 0, out)
        doc = json.loads((self.out / narration_bundle.REVIEW_JSON).read_text())
        self.assertEqual({f["unit_key"] for f in doc["flagged"]}, {f["unit_key"] for f in res["flagged"]})
        self.assertTrue(all(f["action"] == "listen" for f in json.loads(
            (self.root / "quality" / f"{self.job_id}.json").read_text())["flagged"]))

    def test_review_refuses_wrong_score_number(self):
        self.low()
        for wrong in ("62.4", "80", "70"):
            code, out = self.review(*self.score_flags(), "--accept-score", wrong)
            self.assertEqual(code, 5, out)
            self.assertIn("is not the current score", out)
            self.assertFalse(self.out.exists())
        self.assertEqual(self.accepted(), [])

    def test_review_refuses_accept_score_when_score_passes(self):
        self.prepared()
        self.assertTrue(self.state()["passed"])
        code, out = self.review(*self.score_flags(), "--accept-score", f"{self.state()['score']:.1f}")
        self.assertEqual(code, 2, out)
        self.assertIn("already passes", out)
        self.assertFalse(self.out.exists())
        self.assertEqual(self.accepted(), [])

    def test_review_without_accept_score_still_refuses_below_gate(self):
        self.low()
        code, out = self.review(*self.score_flags())
        self.assertEqual(code, 5, out)
        self.assertIn("below 80", out)
        self.assertFalse(self.out.exists())
        self.assertEqual(self.accepted(), [])

    def test_review_accept_score_refuses_while_redo_lines_remain(self):
        self.low(action="redo")
        code, out = self.review(*self.score_flags(), "--accept-score", "62.5")
        self.assertEqual(code, 5, out)
        self.assertIn("redo", out)
        self.assertFalse(self.out.exists())
        self.assertEqual(self.accepted(), [])

    def test_review_accept_score_records_owner_event_like_normal_path(self):
        """The same quality/accepted event the film / bundle-audio path records (cli._quality_gate), same `by`."""
        self.low()
        code, out = self.review(*self.score_flags(), "--accept-score", "62.5")
        self.assertEqual(code, 0, out)
        rec = Record.load(self.root)
        cli._quality_gate(rec, cli._find(rec, self.job_id), mock.Mock(accept_score=62.5), "bundle-audio")
        review, normal = self.accepted()
        self.assertEqual(review["by"], "owner (--accept-score)")
        self.assertEqual(review["command"], narration_bundle.CMD + " --review")
        self.assertEqual({k: v for k, v in review.items() if k != "command"},
                         {k: v for k, v in normal.items() if k != "command"})
        self.assertEqual(set(review), {"job_id", "score", "takes_set_sha256", "command", "by"})
        self.assertEqual(review["score"], 62.5)

    # ---- the release build honours the owner's recorded acceptance of the SAME takes and the EXACT same score
    def accepted_at_review(self, score=62.5):
        """low(), then the owner's --review --accept-score (the recorded event); returns the review mix's hash."""
        self.low(score=score)
        code, out = self.review(*self.score_flags(), "--accept-score", f"{score}")
        self.assertEqual(code, 0, out)
        self.assertEqual(len(self.accepted()), 1)
        return json.loads((self.out / "review.json").read_text())["file_sha256"]

    def test_release_build_honours_recorded_acceptance_same_digest_and_score(self):
        sha = self.accepted_at_review()
        self.approve(listen_sha=sha)
        code, out = self.build()
        self.assertEqual(code, 0, out)
        self.assertIn("accepted by the owner", out)
        self.assertIn("62.5", out)
        self.assertTrue(any(e["stage"] == "bundle_audio" and e["result"] == "narration_only"
                            for e in Record.load(self.root).data["events"]))
        self.assertEqual(len(self.accepted()), 1)      # the build reads the owner's record, it writes none

    def test_release_build_refuses_when_takes_digest_changed_since_acceptance(self):
        sha = self.accepted_at_review()
        self.approve(listen_sha=sha)
        wavs = sorted((self.root / "narration" / self.job_id).glob("*.wav"))
        tei.write_wav(wavs[0], tei._voiced(1.5, 210.0, 98))
        code, out = self.build()
        self.assertNotEqual(code, 0, out)
        self.assertIn("takes_set_sha256 changed since the owner's acceptance", out)
        self.assertNothingBuilt()
        self.assertEqual(len(self.accepted()), 1)

    def test_release_build_refuses_when_score_differs_from_acceptance(self):
        sha = self.accepted_at_review(62.5)
        res = test_quality.low_result(list(cli._job_units(Record.load(self.root), cli._find(Record.load(self.root), self.job_id))[0])[:2], score=70.0)
        with mock.patch.object(quality, "score_narration", side_effect=lambda *a, **k: json.loads(json.dumps(res))):
            self.assertEqual(tei.run("score", self.job_id, "--root", self.root)[0], 0)
        self.approve(listen_sha=sha)
        code, out = self.build()
        self.assertEqual(code, 5, out)
        self.assertIn("score 70.0 differs from the owner's accepted 62.5", out)
        self.assertNothingBuilt()

    def test_release_build_without_any_acceptance_still_refuses_below_gate(self):
        self.low()
        self.approve(listen_sha="0" * 64)
        code, out = self.build()
        self.assertEqual(code, 5, out)
        self.assertIn("below 80", out)
        self.assertNothingBuilt()
        self.assertEqual(self.accepted(), [])

    def test_v1_refuses_an_elevenlabs_job(self):
        """I1 (review of Tasks 3-4): a v1 approval has no full-listen record and no review-mix hash, so it never
        releases an ElevenLabs job, with or without score flags; the refusal names the v2 approval. (Parler jobs
        keep the v1 path: NarrationOnlyTests.)"""
        self.prepared()
        self.approve(listen_sha="0" * 64)
        doc = json.loads((self.root / "maison" / narration_bundle.APPROVAL_FILE).read_text())
        v1 = {"schema": narration_bundle.APPROVAL_SCHEMA, "edition_slug": doc["edition_slug"], "jobs": doc["jobs"],
              "narration_approval": doc["narration_approval"], "release_decision": doc["release_decision"]}
        (self.root / "maison" / narration_bundle.APPROVAL_FILE).write_text(json.dumps(v1), encoding="utf-8")
        for extra in (("--score-dir", self.scores()), ("--score-route", "vcsl"), ("--accept-score", "90")):
            code, out = self.bundle("--narration-only", "--out", self.b, *extra)
            self.assertEqual(code, 2, out)
            self.assertIn("no accepted score" if extra[0] == "--accept-score" else "no score bed", out)
            self.assertNothingBuilt()
        code, out = self.bundle("--narration-only", "--out", self.b, "--frame-dir", self.d / "x")
        self.assertEqual(code, 2, out)
        self.assertIn(narration_bundle.APPROVAL_SCHEMA_V2, out)
        self.assertIn("elevenlabs", out)
        self.assertNothingBuilt()

    def test_stale_takes_refused(self):
        sha = self.ready()
        st = self.state()
        # the approval names other takes than the current ones
        self.approve(listen_sha=sha)
        doc = json.loads((self.root / "maison" / narration_bundle.APPROVAL_FILE).read_text())
        doc["jobs"][0]["takes_set_sha256"] = "f" * 64
        (self.root / "maison" / narration_bundle.APPROVAL_FILE).write_text(json.dumps(doc), encoding="utf-8")
        code, out = self.build()
        self.assertEqual(code, 2, out)
        self.assertIn("approves takes_set_sha256", out)
        self.assertIn(st["digest"], out)
        self.assertNothingBuilt()
        # a take changes after the score and the owner's listen: the score is of other takes than the current ones
        self.approve(listen_sha=sha)
        wavs = sorted((self.root / "narration" / self.job_id).glob("*.wav"))
        self.assertTrue(wavs)
        tei.write_wav(wavs[0], tei._voiced(1.5, 210.0, 98))
        code, out = self.build()
        self.assertEqual(code, 2, out)
        self.assertIn("other takes than the current ones", out)
        self.assertNothingBuilt()
        code, out = self.review(*self.score_flags(), out=self.d / "review2")
        self.assertEqual(code, 2, out)
        self.assertFalse((self.d / "review2").exists())

    def test_v2_refuses_other_score_frames_engine_or_voices(self):
        sha = self.ready()
        good = json.loads((self.root / "maison" / narration_bundle.APPROVAL_FILE).read_text())
        cases = {
            "route": ({"score_bed": {**good["score_bed"], "route": "ace-step:x"}}, "score route"),
            "score hash": ({"score_bed": {"route": "vcsl", "score_sha256": {"u-1": "0" * 64, "u-2": "1" * 64}}},
                           "score hashes"),
            "no bed approved": ({"score_bed": None}, "score_bed null"),
            "frames": ({"frames": {**good["frames"], "closing": "2" * 64}}, "approves frames"),
            "engine": ({"engine": "parler"}, "engine"),
            "voices": ({"voices": {"narrator": "x"}}, "voices"),
            "no voices": ({"voices": []}, "no voices"),
            "no review item": ({"owner_listen": {**good["owner_listen"], "review_item": ""}}, "review_item"),
        }
        for name, (over, why) in cases.items():
            with self.subTest(name):
                self.approve(listen_sha=sha, **over)
                code, out = self.build()
                self.assertEqual(code, 2, out)
                self.assertIn(why, out)
                self.assertNothingBuilt()
        # the approval names a bed, but the build has none
        self.approve(listen_sha=sha)
        code, out = self.build(flags=False)
        self.assertEqual(code, 2, out)
        self.assertIn("score_bed set", out)
        self.assertNothingBuilt()

    def test_v2_refuses_changed_score_files_and_other_frames(self):
        sha = self.ready()
        media.noise_wav(self.scores() / "u-2.wav", 13)   # another bed than the one the owner heard
        code, out = self.build()
        self.assertEqual(code, 2, out)
        self.assertIn("score hashes", out)
        self.assertNothingBuilt()
        media.noise_wav(self.scores() / "u-2.wav", 12)
        d = self.frames_copy()
        tei.write_wav(d / "closing.wav", tei._voiced(1.0, 300.0, 5))
        code, out = self.build("--score-dir", self.scores(), "--score-route", "vcsl", "--frame-dir", d)
        self.assertEqual(code, 2, out)
        self.assertIn("not the closing frame of the narration", out)
        self.assertNothingBuilt()

    def test_v2_refuses_a_bundle_that_is_not_the_reviewed_mix(self):
        """The review hash covers the audio: a changed bed, even one whose approval hashes were also updated."""
        sha = self.ready()
        media.noise_wav(self.scores() / "u-1.wav", 14, colour="white")
        self.approve(listen_sha=sha)            # the score hashes now match the new bed, the review hash does not
        code, out = self.build()
        self.assertEqual(code, 2, out)
        self.assertIn("not the mix the owner heard in full", out)
        self.assertNothingBuilt()

    def test_a_withdrawn_job_is_never_approved(self):
        sha = self.ready()
        self.owner_line(f"      - withdrawn: {self.job_id} (selfish-giant)\n")
        code, out = self.build()
        self.assertEqual(code, 2, out)
        self.assertIn("withdraws", out)
        self.assertNothingBuilt()

    def test_owner_approval_reads_v2(self):
        """`_owner_approval` (scene-voice refusals 4, 5) reads the v2 file as it reads v1: no schema check, and a
        `withdrawn:` line still voids the job."""
        sha = self.ready()
        st = self.state()
        ap = cli._owner_approval(self.root, self.job_id, st["digest"])
        self.assertTrue(ap["ok"] and ap["exists"] and ap["file"])
        self.assertEqual(ap["file_digests"], [st["digest"]])
        self.assertEqual(ap["approved"], st["digest"])
        self.assertFalse(ap["withdrawn"])
        other = cli._owner_approval(self.root, "narration-elevenlabs-00000000", st["digest"])
        self.assertFalse(other["ok"] or other["exists"])
        self.owner_line(f"      - withdrawn: {self.job_id} (selfish-giant)\n")
        ap = cli._owner_approval(self.root, self.job_id, st["digest"])
        self.assertTrue(ap["withdrawn"])
        self.assertFalse(ap["ok"] or ap["exists"])
        self.assertIsNone(ap["approved"])

    def test_a_score_bed_shorter_than_its_chapter_is_refused(self):
        """I3: the audiobook never loops a bed under a chapter longer than it: QC failure naming the chapter
        and both durations; a bed as long as the chapter builds (test_v2_with_score_bed_builds_audiobook)."""
        self.prepared()
        short = self.d / "short-scores"
        short.mkdir()
        for u in ("u-1", "u-2"):
            media.noise_wav(short / f"{u}.wav", 0.5)
        code, out = self.review("--score-dir", short, "--score-route", "vcsl")
        self.assertEqual(code, 5, out)
        self.assertIn("u-1", out)
        self.assertIn("0.5 s", out)
        self.assertIn("must be at least", out)      # a bed continues the opening bed: intro window + narration (no loop, no seam)
        self.assertIn("intro window", out)
        self.assertNotIn("seam", out)
        self.assertFalse((self.out / "review.json").exists())

    def test_v2_is_not_for_parler_titles(self):
        self.prepared()
        with mock.patch.object(cli, "_engine", return_value="parler"):
            code, out = self.review(*self.score_flags())
        self.assertEqual(code, 2, out)
        self.assertIn("ElevenLabs", out)
        self.assertFalse(self.out.exists())

    def test_a_score_flag_pair_is_needed_together(self):
        self.prepared()
        code, out = self.review("--score-dir", self.scores())
        self.assertEqual(code, 2, out)
        self.assertIn("both", out)
        code, out = self.review("--score-dir", self.d / "empty", "--score-route", "vcsl")
        self.assertEqual(code, 2, out)
        self.assertIn("no chapter score", out)
        self.assertFalse(self.out.exists())
