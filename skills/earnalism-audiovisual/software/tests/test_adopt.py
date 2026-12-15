"""G1 adoption: already-imported media bound to one scene's approved shots, verified, recorded, 0 CU, idempotent."""
import hashlib
import io
import json
import subprocess
import unittest
import zipfile
from pathlib import Path

import numpy as np
from PIL import Image

from eav import adopt as adopt_mod
from eav import cli, facegate, film, shotplan, touchup
from eav.record import Record
from tests import test_cli

run = test_cli.run

WAN = "Wan-AI/Wan2.2-TI2V-5B-Diffusers"
DEPTH = "depth-anything/Depth-Anything-V2-Small-hf"
FLUX = "black-forest-labs/FLUX.1-schnell"


def sha(path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def png_bytes(color, size=(320, 180)) -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", size, color).save(buf, format="PNG")
    return buf.getvalue()


def clip(path, size="896x512", frames=121):
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", f"testsrc2=s={size}:r=24:d=6",
                    "-frames:v", str(frames), "-pix_fmt", "yuv420p", str(path)], check=True)


def depth_png(path):
    Image.fromarray(np.tile(np.linspace(0, 65535, 320, dtype=np.uint16), (180, 1))).save(path)


class AdoptTests(unittest.TestCase):
    setUp0 = test_cli.CliTests.setUp
    init_and_plan = test_cli.CliTests.init_and_plan

    def setUp(self):
        self.setUp0()
        self.init_and_plan()
        self.sid = json.loads((self.root / "plan.json").read_text())["plan"]["films"][0]["scenes"][0]["scene_id"]
        self.approve()
        self.still_bytes = png_bytes((10, 120, 200))
        self.stills_job = self.imported("stills", {f"{self.sid}-1--c1.png": self.still_bytes,
                                                   f"{self.sid}-1--c2.png": png_bytes((200, 20, 20))},
                                        {"items": []}, model={"repo": FLUX})
        # a film_clips job eav imported: a depth map made from exactly the picked still
        d = self.d / "depth.png"
        depth_png(d)
        self.depth_job = self.imported("film_clips", {"depth/door.depth.png": d.read_bytes()},
                                       {"items": [], "depth_stills": {"door.png": hashlib.sha256(self.still_bytes).hexdigest()}},
                                       model={"repo": WAN, "depth_repo": DEPTH})
        self.pilot = self.pilot_folder()
        self.spec = self.d / "adopt.json"

    # ------------------------------------------------------------------ fixtures
    def approve(self):
        """Scene 1: shot 1 a layered glide (a still and its depth map), shot 2 a Wan shot of 5.3 s (a two-clip chain)."""
        plan = json.loads((self.root / "plan.json").read_text())
        sc = plan["plan"]["films"][0]["scenes"][0]
        import re
        clauses = [c.strip() for c in re.split(r"(?<=[.])\s+|\n\n", sc["text"]) if c.strip()]
        k = len(clauses)
        spans = [(i * 5.5 / (k - 1) + (0.3 if i else 0.0), (i + 1) * 5.5 / (k - 1)) for i in range(k - 1)] + [(6.2, 11.5)]
        timing = [{"start": round(a, 3), "end": round(b, 3), "text": t} for (a, b), t in zip(spans, clauses)]
        shot = lambda b, tr, **kw: {"beats": b, "subject": "a room", "framing": "wide", "layer": "present",
                                    "transition_in": tr, "bible_refs": [], "sound": {"sfx": [], "music": None}, **kw}
        inp = {"spine": "s", "fidelity": "f", "motifs": ["m"], "timing": timing, "peak": {"shot": 2, "at": 9.0},
               "shots": [shot([0, k - 2], "cut", motion="glide",
                              camera={"move": "push", "zoom": 0.08, "pan_x": 0, "ease": "both"}),
                         shot([k - 1, k - 1], "dissolve", motion="wan", wan_res="896x512", plants=[1],
                              actions=["she turns", "she looks"])]}
        fdir = self.root / "film" / "film-01"
        paths = shotplan.paths(fdir, sc["scene_id"])
        paths["dir"].mkdir(parents=True, exist_ok=True)
        paths["input"].write_text(json.dumps(inp), encoding="utf-8")
        sp = shotplan.plan({**inp, "scene_id": sc["scene_id"], "text": sc["text"]}, timing, {"characters": {}})
        shotplan.write(fdir, shotplan.approve(sp, "claude", "reviewer", input_sha256=shotplan.input_sha256(paths["input"])))

    def imported(self, kind, files, job, model):
        """A job eav imported: its inputs.zip (job.json), its outputs and their recorded sha256, accepted."""
        rec = Record.load(self.root)
        job_id = f"{kind.replace('_', '-')}-{len(rec.data['artifacts']):04d}"
        jdir = self.root / "jobs" / job_id
        jdir.mkdir(parents=True)
        with zipfile.ZipFile(jdir / "inputs.zip", "w") as z:
            z.writestr("job.json", json.dumps({"job_id": job_id, "kind": kind, **job}))
        (jdir / "build-manifest.json").write_text("{}")
        (jdir / "nb.ipynb").write_text("{}")
        rec.add_artifact("colab_job", jdir / "nb.ipynb", {
            "job_id": job_id, "job_kind": kind, "forecast_units": 0.0, "month": "2026-11",
            "inputs_zip": f"jobs/{job_id}/inputs.zip", "manifest": f"jobs/{job_id}/build-manifest.json"})
        rec.event("cli", "job_target", {"job_id": job_id, "target": "film-01", "kind": kind})
        out = self.root / kind / job_id
        for name, data in files.items():
            p = out / name
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(data)
            rec.add_artifact(kind, p, {"job_id": job_id, "job_kind": kind, "model": model, "packages": {"x": "1"}})
        rec.event("import", "accepted", {"job_id": job_id, "kind": kind, "actual_units": 0.5})
        return job_id

    def pilot_folder(self):
        """A pilot "motion" job eav never imported: inputs.zip, its notebook and its own outputs manifest (COMPLETE)."""
        folder = self.d / "pilot" / "motion-pilot9"
        out = folder / "out"
        out.mkdir(parents=True)
        start = png_bytes((90, 90, 40), (896, 512))
        items = [{"key": f"{self.sid}-2a", "image": "start.png", "width": 896, "height": 512, "seed": 1},
                 {"key": f"{self.sid}-2b", "image": None, "width": 896, "height": 512, "seed": 2,
                  "continue_from": f"{self.sid}-2a"}]
        with zipfile.ZipFile(folder / "inputs.zip", "w") as z:
            z.writestr("job.json", json.dumps({"job_id": "motion-pilot9", "kind": "motion", "items": items}))
            z.writestr("start.png", start)
        (folder / "motion.ipynb").write_text(json.dumps({"cells": [{"source": f"DEPTH = '{DEPTH}'"}]}))
        for it in items:
            clip(out / f"{it['key']}.mp4")
        (self.d / "art").mkdir()
        (self.d / "art" / "start-copy.png").write_bytes(start)
        outputs = {p.name: sha(p) for p in sorted(out.iterdir())}
        (out / "manifest.json").write_text(json.dumps({
            "schema": "earnalism.audiovisual-outputs.v1", "job_id": "motion-pilot9", "kind": "motion",
            "status": "COMPLETE", "input_zip_sha256": sha(folder / "inputs.zip"),
            "model": {"repo": WAN, "licence": "apache-2.0"}, "packages": {"diffusers": "0.37.0"}, "outputs": outputs}))
        return folder

    def write_spec(self, **parts):
        self.spec.write_text(json.dumps({"scene": self.sid, "sources": {"motion-pilot9": {"folder": "pilot/motion-pilot9"}},
                                         **parts}), encoding="utf-8")

    def full_spec(self):
        s = self.sid
        self.write_spec(
            stills={f"{s}-1": {"job": self.stills_job, "file": f"{s}-1--c1.png"}},
            depth={f"{s}-1": {"job": self.depth_job, "file": "door.depth.png"}},
            clips={"2": {"job": "motion-pilot9", "takes": [f"{s}-2a", f"{s}-2b"],
                         "art": {"file": "art/start-copy.png", "reason": "the owner's start still, copied by hand"}}})

    def adopt(self):
        return run("adopt", "--root", self.root, "--spec", self.spec)

    def adopted_jobs(self):
        return [j for j in cli._jobs(Record.load(self.root)) if j["adopted"]]

    # ------------------------------------------------------------------ tests
    def test_adopts_a_clip_chain_a_still_and_its_depth_map_into_the_scene_flow(self):
        ledger_before = self.ledger.read_bytes() if self.ledger.exists() else None
        self.full_spec()
        code, out = self.adopt()
        self.assertEqual(code, 0, out)
        rec = Record.load(self.root)
        s = self.sid
        picks = cli._scene_picks(rec, "film-01", s)                  # where film --shots reads stills
        self.assertEqual(picks[f"{s}-1"]["sha256"], hashlib.sha256(self.still_bytes).hexdigest())
        items = cli._film_clip_items(rec, "film-01")                  # where pick_wan_clips reads takes
        chain = film.pick_wan_clips([c["item"] for c in items.values()], s, 2)
        self.assertEqual(chain, [f"{s}-2a", f"{s}-2b"])
        maps = cli._depth_maps(rec, "film-01")                        # where glides read depth maps
        self.assertIn((f"{s}-1.png", picks[f"{s}-1"]["sha256"]), maps)
        for k in chain:                                               # gated on adoption: a verdict is on record
            mj = self.root / "film_clips" / items[k]["job_id"] / "clips" / f"{k}.motion.json"
            self.assertTrue(mj.is_file())
            self.assertIn(mj.relative_to(self.root).as_posix(),
                          [a["path"] for a in rec.data["artifacts"] if a["kind"] == "motion_gate"])
        doc = json.loads(next(j for j in self.adopted_jobs() if j["kind"] == "film_clips")["adoption"].read_text())
        self.assertEqual(doc["spent_cu"], 0)
        self.assertEqual(doc["binding"]["clips"]["2"]["licence"], {"model": WAN, "licence": "Apache-2.0"})
        self.assertEqual(doc["binding"]["clips"]["2"]["source"]["origin"], "folder")
        self.assertEqual(doc["binding"]["depth"][f"{s}-1"]["licence"]["model"], DEPTH)
        self.assertIn("identical to the start image", doc["binding"]["clips"]["2"]["art"]["relation"])
        self.assertEqual((self.ledger.read_bytes() if self.ledger.exists() else None), ledger_before)   # 0 CU
        voice = self.root / "film" / "film-01" / "voice" / f"{s}.wav"   # the scene's voice is in place
        voice.parent.mkdir(parents=True, exist_ok=True)
        voice.write_bytes(b"RIFF")
        nxt = cli.next_action(self.root, s)
        self.assertIn("music.json", nxt)                              # stills, takes and depth are bound

    def test_readoption_is_a_no_op(self):
        self.full_spec()
        self.assertEqual(self.adopt()[0], 0)
        before = (self.root / "record.json").read_bytes()
        code, out = self.adopt()
        self.assertEqual(code, 0, out)
        self.assertIn("Already adopted", out)
        self.assertEqual((self.root / "record.json").read_bytes(), before)

    def test_sha_mismatch_is_refused_and_nothing_is_written(self):
        self.full_spec()
        (self.root / "stills" / self.stills_job / f"{self.sid}-1--c1.png").write_bytes(png_bytes((1, 2, 3)))
        before = (self.root / "record.json").read_bytes()
        code, out = self.adopt()
        self.assertEqual(code, 2, out)
        self.assertIn("sha256", out)
        self.assertIn("not the file the job made", out)
        self.assertEqual((self.root / "record.json").read_bytes(), before)
        self.assertFalse(self.adopted_jobs())

    def test_pilot_folder_whose_manifest_does_not_match_is_refused(self):
        self.full_spec()
        clip(self.pilot / "out" / f"{self.sid}-2b.mp4", frames=100)        # not the take the manifest names
        code, out = self.adopt()
        self.assertEqual(code, 2, out)
        self.assertIn("differs from the", out)
        self.assertFalse(self.adopted_jobs())

    def test_a_depth_map_of_another_image_is_refused(self):
        s = self.sid
        self.write_spec(stills={f"{s}-1": {"job": self.stills_job, "file": f"{s}-1--c2.png"}},
                        depth={f"{s}-1": {"job": self.depth_job, "file": "door.depth.png"}})
        code, out = self.adopt()
        self.assertEqual(code, 2, out)
        self.assertIn("no depth map matches it", out)
        self.assertFalse(self.adopted_jobs())
        # the still alone adopts; its glide still refuses at assembly, as before, for want of a depth map
        self.write_spec(stills={f"{s}-1": {"job": self.stills_job, "file": f"{s}-1--c2.png"}})
        code, out = self.adopt()
        self.assertEqual(code, 0, out)
        self.assertIn("have no depth map yet", out)
        rec = Record.load(self.root)
        shot = next(x for x in shotplan.require_approved(self.root / "film" / "film-01", s)["shots"] if x["n"] == 1)
        stills_dir, _ = cli._cinematic_stills(rec, "film-01", [(s, {"shots": [shot]}, None)], self.d / "out")
        with self.assertRaises(cli.Stop) as stop:
            cli._shot_assets(rec, "film-01", s, shot, {}, {}, stills_dir, cli._depth_maps(rec, "film-01"))
        self.assertIn("has no depth map", str(stop.exception))

    def test_hand_copied_file_needs_a_reason_and_its_provenance_is_traced(self):
        s = self.sid
        copy = self.d / "art" / "eye.png"
        copy.write_bytes(self.still_bytes)                                   # a hand copy of the job's c1
        self.write_spec(stills={f"{s}-1": {"file": "art/eye.png"}})
        code, out = self.adopt()
        self.assertEqual(code, 2, out)
        self.assertIn("needs the operator's \"reason\"", out)
        self.assertFalse(self.adopted_jobs())
        self.write_spec(stills={f"{s}-1": {"file": "art/eye.png", "reason": "owner-picked, corrected eye"}})
        code, out = self.adopt()
        self.assertEqual(code, 0, out)
        doc = json.loads(self.adopted_jobs()[0]["adoption"].read_text())
        hand = doc["binding"]["stills"][f"{s}-1"]
        self.assertEqual(hand["hand_copied"]["sha256"], hashlib.sha256(self.still_bytes).hexdigest())
        self.assertEqual(hand["hand_copied"]["reason"], "owner-picked, corrected eye")
        self.assertIn({"job_id": self.stills_job, "file": f"{s}-1--c1.png", "relation": "identical to the job's output"},
                      hand["hand_copied"]["traced"])
        self.assertEqual(hand["licence"]["model"], FLUX)

    def stills_of_shot_1(self):
        rec = Record.load(self.root)
        sp = shotplan.require_approved(self.root / "film" / "film-01", self.sid)
        shot = next(x for x in sp["shots"] if x["n"] == 1)
        return lambda: cli._cinematic_stills(Record.load(self.root), "film-01", [(self.sid, {"shots": [shot]}, None)],
                                             self.d / "out")

    def test_untraced_hand_copy_needs_a_gate_reason_and_blocks_release(self):
        """I2: an untraced hand copy has no gate verdict and no verified licence: film --shots refuses it until a
        reason is recorded, and then carries its licence (None) as a release blocker."""
        s = self.sid
        (self.d / "art" / "lane.png").write_bytes(png_bytes((5, 5, 60)))
        self.write_spec(stills={f"{s}-1": {"file": "art/lane.png", "reason": "night lane used in the pilots"}})
        code, out = self.adopt()
        self.assertEqual(code, 0, out)
        self.assertIn("licence unverified", out)
        stills = self.stills_of_shot_1()
        with self.assertRaises(cli.Stop) as stop:
            stills()
        self.assertIn("never enter the film ungated", str(stop.exception))
        (self.root / "picks" / "gate-overrides.json").write_text(json.dumps({f"{s}-1": "owner viewed it at full size"}))
        _, info = stills()
        self.assertEqual(info["gate_overrides"], {f"{s}-1": "owner viewed it at full size"})
        self.assertEqual([(b["key"], b["licence"]) for b in info["release_blockers"]], [(f"{s}-1", None)])
        self.assertEqual([b["key"] for b in cli._release_blockers(Record.load(self.root))], [f"{s}-1"])

    def test_declared_derivation_inherits_only_a_verified_source_licence_with_a_warning(self):
        s = self.sid
        (self.d / "art" / "touched.png").write_bytes(png_bytes((11, 121, 201)))     # a hand touch-up of c1
        entry = {"file": "art/touched.png", "reason": "lettering painted out by hand",
                 "from": {"job": self.stills_job, "file": f"{s}-1--c1.png"}}
        self.write_spec(stills={f"{s}-1": entry})
        src = self.root / "stills" / self.stills_job / f"{s}-1--c1.png"
        src.write_bytes(png_bytes((1, 1, 1)))                                        # the source no longer verifies
        code, out = self.adopt()
        self.assertEqual(code, 2, out)
        self.assertIn("not the file the job made", out)
        src.write_bytes(self.still_bytes)
        code, out = self.adopt()
        self.assertEqual(code, 0, out)
        self.assertIn(f"inherited from {self.stills_job}/{s}-1--c1.png", out)
        b = json.loads(self.adopted_jobs()[0]["adoption"].read_text())["binding"]["stills"][f"{s}-1"]
        self.assertEqual(b["licence"]["model"], FLUX)
        self.assertIn("not verified", b["hand_copied"]["declared_from"]["relation"])
        with self.assertRaises(cli.Stop):                                            # no gate verdict of its own
            self.stills_of_shot_1()()
        self.assertEqual(cli._release_blockers(Record.load(self.root)), [])           # its licence is the source's

    def test_adoption_needs_the_approved_paper_edit(self):
        fdir = self.root / "film" / "film-01"
        sp = json.loads((fdir / "shots" / f"{self.sid}.json").read_text())
        sp.pop("approved", None)
        (fdir / "shots" / f"{self.sid}.json").write_text(json.dumps(sp))
        self.full_spec()
        code, out = self.adopt()
        self.assertEqual(code, 2, out)
        self.assertIn("plan-shots", out)

    def test_a_hosted_shot_is_not_bound_by_adopt_clips(self):
        """Owner-approved hosted route (7 Dec 2026): a hosted shot's clip comes only through `import-hosted` (terms, credit
        caps, gates); `adopt` refuses it and names the command. Wan shots are unchanged (the tests above)."""
        sp = shotplan.require_approved(self.root / "film" / "film-01", self.sid)
        shots = {1: {"n": 1, "motion": "hosted"}}
        with self.assertRaises(adopt_mod.Refused) as e:
            cli._adopt_clips(Record.load(self.root), {"clips": {"1": {"job": "x", "takes": ["k"]}}}, self.d, self.sid,
                             sp, shots, lambda job: None)
        self.assertIn("import-hosted", str(e.exception))
        with self.assertRaises(adopt_mod.Refused) as e:     # a glide shot still says it is not a wan shot
            cli._adopt_clips(Record.load(self.root), {"clips": {"1": {"job": "x", "takes": ["k"]}}}, self.d, self.sid,
                             sp, {1: {"n": 1, "motion": "glide"}}, lambda job: None)
        self.assertIn("not a wan shot", str(e.exception))

    # ------------------------------------------------------------------ still touch-ups bound to a shot
    def dotted_job(self, model):
        """An imported stills job whose shot-1 candidate has a red dot a touch-up can paint out."""
        img = np.zeros((180, 320, 3), np.uint8)
        img[:] = (10, 120, 200)
        img[50:56, 100:106] = (220, 20, 30)
        buf = io.BytesIO()
        Image.fromarray(img).save(buf, format="PNG")
        return self.imported("stills", {f"{self.sid}-1--c1.png": buf.getvalue()}, {"items": []}, model=model)

    def touch(self, job, job_id="touchup-shot1", scene=None):
        spec = self.d / f"{job_id}.json"
        spec.write_text(json.dumps({**({"scene": scene} if scene else {}), "items": [
            {"key": f"{self.sid}-1", "source": {"job": job, "file": f"{self.sid}-1--c1.png"},
             "ops": [{"op": "inpaint", "box": [95, 45, 111, 61], "radius": 5}]}]}), encoding="utf-8")
        return run("touchup", "--root", self.root, "--film", 1, "--spec", spec, "--job-id", job_id)

    def test_scene_bound_touchup_pick_binds_the_shot_with_the_inherited_licence(self):
        s, job = self.sid, self.dotted_job({"repo": FLUX})
        code, out = self.touch(job, scene=s)
        self.assertEqual(code, 0, out)
        self.assertIn(f"inherited from stills/{job}/{s}-1--c1.png (verified)", out)
        rec = Record.load(self.root)
        row = next(j for j in cli._jobs(rec) if j["job_id"] == "touchup-shot1")
        self.assertEqual(row["scene"], s)
        self.assertEqual(cli._job_json(row), {})                       # a local job: no inputs.zip, no crash
        man = json.loads((self.root / "jobs" / "touchup-shot1" / "touchup-manifest.json").read_text())
        self.assertEqual((man["scene"], man["items"][0]["licence"]), (s, {"model": FLUX, "licence": "Apache-2.0"}))
        self.assertFalse(cli._job_gated(rec, "touchup-shot1"))          # provenance, never a gate verdict
        choices = self.d / "choices.json"
        choices.write_text(json.dumps({f"{s}-1": 1}))
        code, out = run("pick", "--root", self.root, "--job", "touchup-shot1", "--choices", choices)
        self.assertEqual(code, 0, out)
        picks = cli._scene_picks(Record.load(self.root), "film-01", s)  # where film --shots reads stills
        self.assertEqual(picks[f"{s}-1"]["job_id"], "touchup-shot1")
        self.assertEqual(picks[f"{s}-1"]["sha256"], sha(self.root / "touchup" / "touchup-shot1" / f"{s}-1--c1.png"))

    def test_scene_bound_touchup_needs_a_key_of_the_scene_and_the_approved_plan(self):
        job = self.dotted_job({"repo": FLUX})
        before = (self.root / "record.json").read_bytes()
        scenes = json.loads((self.root / "plan.json").read_text())["plan"]["films"][0]["scenes"]
        other = scenes[1]["scene_id"]                                # a real scene of the plan, not approved
        for scene, words in (("f01s999", "not made"), (other, "not made")):
            code, out = self.touch(job, scene=scene)
            self.assertEqual(code, 2, out)
            self.assertIn(words, out)
        # the approved scene, but a key _scene_picks would never bind to it (<scene>-extra-1): a real imported
        # still with that key, no monkeypatching (touch-up review minor)
        buf = io.BytesIO()
        Image.fromarray(np.full((180, 320, 3), 90, np.uint8)).save(buf, format="PNG")
        extra = self.imported("stills", {f"{self.sid}-extra-1--c1.png": buf.getvalue()}, {"items": []},
                              model={"repo": FLUX})
        before = (self.root / "record.json").read_bytes()
        spec = self.d / "foreign.json"
        spec.write_text(json.dumps({"scene": self.sid, "items": [
            {"key": f"{self.sid}-extra-1", "source": {"job": extra, "file": f"{self.sid}-extra-1--c1.png"},
             "ops": [{"op": "inpaint", "box": [95, 45, 111, 61], "radius": 5}]}]}), encoding="utf-8")
        code, out = run("touchup", "--root", self.root, "--film", 1, "--spec", spec, "--job-id", "touchup-foreign")
        self.assertEqual(code, 2, out)
        self.assertIn("is not a key of scene", out)
        self.assertEqual((self.root / "record.json").read_bytes(), before)
        self.assertFalse((self.root / "touchup").exists())

    def test_touchup_refuses_without_opencv_and_writes_nothing(self):
        """Touch-up review minor: the OpenCV-missing refusal had no test."""
        job = self.dotted_job({"repo": FLUX})
        before = (self.root / "record.json").read_bytes()
        saved = touchup.cv2
        touchup.cv2 = None
        try:
            code, out = self.touch(job, scene=self.sid)
        finally:
            touchup.cv2 = saved
        self.assertEqual(code, 2, out)
        self.assertIn("opencv-python-headless", out)
        self.assertEqual((self.root / "record.json").read_bytes(), before)
        self.assertFalse((self.root / "touchup").exists())
        self.assertEqual([p.name for p in self.root.iterdir() if p.name.startswith(".touchup-")], [])

    def test_a_touched_pick_is_refused_at_film_when_the_face_gate_cannot_run(self):
        """Touch-up review minor: film --shots refuses a touched still it cannot face-gate (OpenCV missing)."""
        self.picked_face_touchup("one")
        self.overrides(**{f"{self.sid}-1": "owner viewed the touch-up at full size"})
        stills = self.stills_of_shot_1()
        saved = facegate.cv2
        facegate.cv2 = None
        try:
            with self.assertRaises(cli.Stop) as stop:
                stills()
        finally:
            facegate.cv2 = saved
        self.assertIn("cannot be face-gated: OpenCV is not importable", str(stop.exception))

    def test_touchup_output_is_adopted_by_hand_copy_with_the_source_licence(self):
        """The 7-c1 route inside one root: a touch-up's output traced to its job, no crash on the job's missing
        inputs.zip, the licence inherited from the verified source still, no gate verdict of its own."""
        s, job = self.sid, self.dotted_job({"repo": FLUX})
        self.assertEqual(self.touch(job)[0], 0)
        (self.d / "art" / "touched.png").write_bytes(
            (self.root / "touchup" / "touchup-shot1" / f"{s}-1--c1.png").read_bytes())
        self.write_spec(stills={f"{s}-1": {"file": "art/touched.png", "reason": "dot painted out (touch-up)",
                                           "from": {"job": job, "file": f"{s}-1--c1.png"}}})
        code, out = self.adopt()
        self.assertEqual(code, 0, out)
        self.assertIn("inherited from touchup-shot1", out)
        b = json.loads(self.adopted_jobs()[0]["adoption"].read_text())["binding"]["stills"][f"{s}-1"]
        self.assertEqual(b["licence"], {"model": FLUX, "licence": "Apache-2.0"})
        self.assertEqual(b["hand_copied"]["traced"][0]["job_id"], "touchup-shot1")
        self.assertTrue(cli._ungated_copy(b))                         # film --shots needs a recorded reason
        self.assertEqual(cli._release_blockers(Record.load(self.root)), [])
        self.assertEqual(cli._scene_picks(Record.load(self.root), "film-01", s)[f"{s}-1"]["sha256"],
                         sha(self.d / "art" / "touched.png"))

    def test_touchup_of_an_unverified_source_is_refused(self):
        s, job = self.sid, self.dotted_job({})                       # no model licence on record
        before = (self.root / "record.json").read_bytes()
        code, out = self.touch(job, scene=s)                         # bound to a scene: refused, nothing written
        self.assertEqual(code, 2, out)
        self.assertIn("unverified source", out)
        self.assertEqual((self.root / "record.json").read_bytes(), before)
        code, out = self.touch(job)                                  # unbound: made, with a warning
        self.assertEqual(code, 0, out)
        self.assertIn("cannot be bound to a scene or adopted", out)
        (self.d / "art" / "touched.png").write_bytes(
            (self.root / "touchup" / "touchup-shot1" / f"{s}-1--c1.png").read_bytes())
        self.write_spec(stills={f"{s}-1": {"file": "art/touched.png", "reason": "dot painted out (touch-up)"}})
        before = (self.root / "record.json").read_bytes()
        code, out = self.adopt()
        self.assertEqual(code, 2, out)
        self.assertIn("unverified source", out)
        self.assertEqual((self.root / "record.json").read_bytes(), before)

    # ------------------------------------------------------------------ a take's frame touched up into a shot still
    def take_job(self, model=None, name=None):
        """An imported film_clips job holding one Wan take of the scene (testsrc2, 121 frames, 896x512)."""
        c = self.d / "take.mp4"
        clip(c)
        return self.imported("film_clips", {f"clips/{name or self.sid + '-9r'}.mp4": c.read_bytes()},
                             {"items": []}, model={"repo": WAN, "depth_repo": DEPTH} if model is None else model)

    def touch_frame(self, job, frame=96, job_id="touchup-frame", scene=True, name=None):
        spec = self.d / f"{job_id}.json"
        spec.write_text(json.dumps({**({"scene": self.sid} if scene else {}), "items": [
            {"key": f"{self.sid}-1", "source": {"job": job, "file": name or f"{self.sid}-9r.mp4", "frame": frame},
             "ops": [{"op": "fill", "box": [400, 300, 460, 360], "sample": [10, 500]}]}]}), encoding="utf-8")
        return run("touchup", "--root", self.root, "--film", 1, "--spec", spec, "--job-id", job_id)

    def test_touchup_of_a_take_frame_derives_from_the_verified_take_and_binds_the_shot(self):
        s, job = self.sid, self.take_job()
        take = self.root / "film_clips" / job / "clips" / f"{s}-9r.mp4"
        take_sha = sha(take)
        code, out = self.touch_frame(job)
        self.assertEqual(code, 0, out)
        self.assertIn(f"derived from frame 96 of the take film_clips/{job}/clips/{s}-9r.mp4 (verified", out)
        self.assertIn(f"inherited from film_clips/{job}/clips/{s}-9r.mp4 (verified)", out)
        self.assertEqual(sha(take), take_sha)                                  # the source take is never modified
        # the recorded frame is exactly ffmpeg's frame 96 of the take, decoded losslessly
        ref = self.d / "f96.png"
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(take), "-vf", r"select=eq(n\,96)",
                        "-vsync", "0", "-frames:v", "1", str(ref)], check=True)
        frame_png = self.root / "jobs" / "touchup-frame" / f"{s}-1.frame-96.png"
        self.assertTrue(np.array_equal(np.asarray(Image.open(frame_png)), np.asarray(Image.open(ref))))
        man = json.loads((self.root / "jobs" / "touchup-frame" / "touchup-manifest.json").read_text())
        row = man["items"][0]
        self.assertEqual((row["source"], row["source_sha256"], row["source_frame"], row["source_frame_sha256"],
                          row["licence"]),
                         (f"film_clips/{job}/clips/{s}-9r.mp4", take_sha, 96, sha(frame_png),
                          {"model": WAN, "licence": "Apache-2.0"}))
        # 0 px changed outside the op's box
        cand = np.asarray(Image.open(self.root / "touchup" / "touchup-frame" / f"{s}-1--c1.png")).astype(int)
        src = np.asarray(Image.open(frame_png)).astype(int)
        changed = np.argwhere((cand != src).any(axis=2))
        self.assertTrue(len(changed))
        self.assertTrue(((changed[:, 0] >= 300) & (changed[:, 0] < 360) & (changed[:, 1] >= 400)
                         & (changed[:, 1] < 460)).all())
        rec = Record.load(self.root)
        kinds = {a["kind"]: a for a in rec.data["artifacts"] if a["meta"].get("job_id") == "touchup-frame"}
        self.assertEqual(kinds["touchup_source_frame"]["sha256"], sha(frame_png))
        self.assertEqual((kinds["touchup"]["meta"]["source_frame"], kinds["touchup"]["meta"]["model"]),
                         (96, {"repo": WAN}))
        choices = self.d / "choices.json"
        choices.write_text(json.dumps({f"{s}-1": 1}))
        code, out = run("pick", "--root", self.root, "--job", "touchup-frame", "--choices", choices)
        self.assertEqual(code, 0, out)
        picks = cli._scene_picks(Record.load(self.root), "film-01", s)
        self.assertEqual(picks[f"{s}-1"]["job_id"], "touchup-frame")
        with self.assertRaises(cli.Stop) as stop:                              # still needs a reason at film --shots
            self.stills_of_shot_1()()
        self.assertIn("touch-ups with no still-gate verdict", str(stop.exception))

    def test_touchup_of_a_take_frame_refusals_leave_nothing_behind(self):
        s, job = self.sid, self.take_job()
        other = self.take_job(name="f09s001-2a")                               # a take of another scene
        unlicensed = self.take_job(model={})                                   # no model licence on record
        before = (self.root / "record.json").read_bytes()
        for kw, words in (({"scene": False}, "must be bound to a scene"),
                          ({"frame": 500}, "has no frame 500"),
                          ({"frame": -1}, "frame number from 0"),
                          ({"name": f"{s}-9x.mp4"}, "is not a recorded take"),
                          ({"job": other, "name": "f09s001-2a.mp4"}, "is not a take of the key's scene"),
                          ({"job": unlicensed}, "unverified source")):
            args = {"job": job, **kw}
            code, out = self.touch_frame(args.pop("job"), **args)
            self.assertEqual(code, 2, (kw, out))
            self.assertIn(words, out)
            self.assertEqual((self.root / "record.json").read_bytes(), before)
            self.assertFalse((self.root / "touchup").exists())
            self.assertEqual(list(self.root.glob(".touchup-*")), [])
        take = self.root / "film_clips" / job / "clips" / f"{s}-9r.mp4"
        take.write_bytes(take.read_bytes() + b"x")                             # changed since import
        code, out = self.touch_frame(job)
        self.assertEqual(code, 2, out)
        self.assertIn("the take changed since import", out)

    # ------------------------------------------------------------------ a touch-up pick is gated in the cut
    def picked_face_touchup(self, right):
        """A scene-bound touch-up of a verified face still (a wall corner repainted, the eyes untouched), picked."""
        from tests.test_facegate import face
        buf = io.BytesIO()
        face(right=right).save(buf, format="PNG")
        job = self.imported("stills", {f"{self.sid}-1--c1.png": buf.getvalue()}, {"items": []}, model={"repo": FLUX})
        spec = self.d / "face-touch.json"
        spec.write_text(json.dumps({"scene": self.sid, "items": [
            {"key": f"{self.sid}-1", "source": {"job": job, "file": f"{self.sid}-1--c1.png"},
             "ops": [{"op": "fill", "box": [0, 0, 12, 12], "sample": [30, 30]}]}]}), encoding="utf-8")
        code, out = run("touchup", "--root", self.root, "--film", 1, "--spec", spec, "--job-id", "touchup-face")
        self.assertEqual(code, 0, out)
        self.assertIn("film --shots refuses it until picks/gate-overrides.json holds a reason", out)
        choices = self.d / "choices.json"
        choices.write_text(json.dumps({f"{self.sid}-1": 1}))
        self.assertEqual(run("pick", "--root", self.root, "--job", "touchup-face", "--choices", choices)[0], 0)
        return self.root / "touchup" / "touchup-face" / f"{self.sid}-1--c1.png"

    def overrides(self, **entries):
        (self.root / "picks").mkdir(exist_ok=True)
        (self.root / "picks" / "gate-overrides.json").write_text(json.dumps(entries), encoding="utf-8")

    def test_touchup_pick_needs_a_reason_at_film_shots_and_is_face_gated(self):
        s = self.sid
        touched = self.picked_face_touchup("one")
        stills = self.stills_of_shot_1()
        with self.assertRaises(cli.Stop) as stop:                    # no reason: never enters the film ungated
            stills()
        self.assertIn("touch-ups with no still-gate verdict", str(stop.exception))
        self.overrides(**{f"{s}-1": "owner viewed the touch-up at full size; source gate quoted"})
        _, info = stills()
        self.assertEqual(info["gate_overrides"], {f"{s}-1": "owner viewed the touch-up at full size; source gate quoted"})
        faces = info["picks"][f"{s}-1"]["faces"]
        self.assertEqual((faces["verdict"], faces["sha256"]), ("pass", sha(touched)))
        self.assertTrue((self.root / faces["face_json"]).is_file())  # the verdict is recorded beside qc's

    def test_touchup_pick_with_a_double_pupil_fails_film_and_qc_unless_a_faces_reason(self):
        s = self.sid
        touched = self.picked_face_touchup("two")
        self.overrides(**{f"{s}-1": "owner viewed the touch-up at full size"})
        stills = self.stills_of_shot_1()
        with self.assertRaises(cli.Stop) as stop:
            stills()
        self.assertIn("fail the face and eye gate", str(stop.exception))
        rec = Record.load(self.root)
        media, _ = cli._scene_face_media(rec, "film-01", s)          # qc judges the touched file the cut records
        still = next(m for m in media if m["key"] == f"{s}-1")
        self.assertEqual((still["path"], still["sha256"]),
                         (touched.relative_to(self.root).as_posix(), sha(touched)))
        res = cli._scene_faces(rec, "film-01", s, [still])
        self.assertEqual(res["fails"], [f"{s}-1"])
        self.assertIn("double_pupil", [f["kind"] for f in res["flagged"]])
        self.overrides(**{f"{s}-1": "owner viewed the touch-up at full size",
                          f"faces:{s}-1": "owner: the second pupil is a reflection, kept"})
        _, info = stills()
        self.assertEqual(info["picks"][f"{s}-1"]["faces"]["verdict"], "fail")
        self.assertIn("reflection", info["picks"][f"{s}-1"]["faces"]["override"])
        self.assertEqual(cli._scene_faces(Record.load(self.root), "film-01", s, [still])["fails"], [])


class ComposedMusicAdoptTests(unittest.TestCase):
    """Stems composed locally from the CC0 VCSL kit (compose.render, imported with the sha256 of every output) are
    adopted only with their owned-composition licences.json, re-verified at adoption against compose.check_kit() and
    the kit manifest (R6), and that record travels with the stems so a later `cue` re-verifies it in the new root."""
    setUp0, init_and_plan = AdoptTests.setUp0, AdoptTests.init_and_plan
    setUp, approve, imported = AdoptTests.setUp, AdoptTests.approve, AdoptTests.imported
    pilot_folder = AdoptTests.pilot_folder
    write_spec, adopt, adopted_jobs = AdoptTests.write_spec, AdoptTests.adopt, AdoptTests.adopted_jobs

    def composed(self, mutate=None, drop=()):
        """A locally composed music job of this scene, imported: its stems and licences.json with the recorded sha256
        and the composer's model block. `mutate(records)` edits licences.json before the import records it; `drop`
        names outputs the import did not record."""
        from eav import compose, scorearc, stylepacks
        plan = {"plan": {"films": [{"scenes": [{"scene_id": self.sid, "seconds": 4.0}]}]}}
        arc = scorearc.propose(self.d, stylepacks.load("fable"), plan, None, "ed1")
        out = self.d / f"composed-{len(list(self.d.glob('composed-*')))}"
        compose.render(arc, self.sid, 4.0, out)
        model = json.loads((out / "manifest.json").read_text(encoding="utf-8"))["model"]
        if mutate:
            lic = out / "licences.json"
            records = json.loads(lic.read_text(encoding="utf-8"))
            mutate(records)
            lic.write_text(json.dumps(records, indent=1, sort_keys=True) + "\n", encoding="utf-8")
        files = {p.name: p.read_bytes() for p in sorted(out.iterdir()) if p.name != "manifest.json" and p.name not in drop}
        return self.imported("music", files, {"items": [], "route": "local"}, model=model)

    def adopt_music(self, job):
        self.write_spec(music={"job": job})
        return self.adopt()

    def refused(self, job, *words):
        before = (self.root / "record.json").read_bytes()
        code, out = self.adopt_music(job)
        self.assertEqual(code, 2, out)
        for w in words:
            self.assertIn(w, out)
        self.assertEqual((self.root / "record.json").read_bytes(), before)
        self.assertFalse(self.adopted_jobs())
        self.assertFalse([p for p in (self.root / "music").iterdir() if p.name.startswith("adopt-")])

    def test_adopt_composed_stems_require_matching_licence_record(self):
        def no_record(records):
            del records[sorted(records)[0]]
        self.refused(self.composed(mutate=no_record), "no licence record")
        self.refused(self.composed(drop=("licences.json",)), "licences.json")

        def not_owned(records):
            first = records[sorted(records)[0]]
            first["basis"].pop("rule")
            first["licence"] = "CC-BY-4.0"
        self.refused(self.composed(mutate=not_owned), "the record lacks")
        job = self.composed()   # the job as compose and the importer leave it: adopted
        lic = self.root / "music" / job / "licences.json"
        lic.write_bytes(lic.read_bytes() + b" ")   # a licences.json edited after the import is not the recorded one
        self.refused(job, "licences.json", "not the file the job made")
        code, out = self.adopt_music(self.composed())
        self.assertEqual(code, 0, out)

    def test_adopt_refuses_composed_stems_with_altered_sample_hash(self):
        def other_sample(records):
            records[sorted(records)[-1]]["basis"]["samples"][0]["sha256"] = "0" * 64
        self.refused(self.composed(mutate=other_sample), "not the verified kit's")
        from unittest import mock
        from eav import compose
        job = self.composed()
        with mock.patch.object(compose, "check_kit", return_value=["a sample's sha256 differs from the manifest"]):
            self.refused(job, "does not verify")

    def test_adopted_composed_stems_carry_their_licence_record_into_the_child(self):
        from eav import compose, cue
        job = self.composed()
        code, out = self.adopt_music(job)
        self.assertEqual(code, 0, out)
        [adopted] = [j for j in self.adopted_jobs() if j["kind"] == "music"]
        dest = self.root / "music" / adopted["job_id"]
        src_lic = self.root / "music" / job / "licences.json"
        self.assertEqual((dest / "licences.json").read_bytes(), src_lic.read_bytes())
        doc = json.loads((self.root / "jobs" / adopted["job_id"] / "adoption.json").read_text(encoding="utf-8"))
        self.assertEqual(doc["files"]["licences.json"], sha(src_lic))
        self.assertEqual(doc["binding"]["music"]["licence"], {"model": compose.COMPOSER, "licence": compose.CC0})
        jj = cli._job_json(adopted)   # what `cue` reads: a composed job, so its records are re-verified there
        self.assertTrue(jj.get("route") == "local" and jj.get("model") == compose.COMPOSER)
        self.assertEqual(cue.stem_licence_problems(dest, composed=True), [])
        code, out = run("cue", "--root", self.root, "--film", 1, "--scene", self.sid, "--stems", adopted["job_id"],
                        "--pick", "--tonic", "D")
        self.assertEqual(code, 0, out)
        (dest / "licences.json").write_text("{}", encoding="utf-8")   # the record gone: the adopted cue refuses
        code, out = run("cue", "--root", self.root, "--film", 1, "--scene", self.sid, "--stems", adopted["job_id"])
        self.assertNotEqual(code, 0, out)
        self.assertIn("no licence record", out)


if __name__ == "__main__":
    unittest.main()
