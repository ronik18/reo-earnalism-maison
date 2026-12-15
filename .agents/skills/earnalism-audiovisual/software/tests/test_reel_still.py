"""The $0 reel route: an excerpt of the film's own narration as reel narration, and reel shots rendered locally
from recorded stills (a portrait glide or a 9:16 pan window), recorded as reel_clip artifacts of job_kind
"reel_still" and never as a Wan import."""
import hashlib
import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from PIL import Image

from eav import cli
from eav.record import Record, sha256_file
from eav.voice import voice_units
from tests.test_cli import RATES, RoundTwo, run

PRE = "The children ran away from the cold garden that winter."
LINES = [
    "The giant came home to his garden.",
    "He saw the children playing under the peach trees.",
    "He shouted at them in a very gruff voice.",
    "The children ran away as fast as they could.",
    "The giant built a high wall all around it.",
    "He put up a notice board for trespassers there.",
    "The poor children had nowhere to play after that.",
    "They tried to play on the dusty hard road.",
    "The road was full of sharp stones and dust.",
    "They wandered round the high wall when school ended.",
    "They talked about the beautiful garden inside the wall.",
    "They remembered how happy they had been in there.",
    "And the giant sat alone behind the wall again.",
]
POST = "Spring never came to the garden of the giant."
LONG = ("The snow covered up the grass with her great white cloak, and the frost painted all the trees silver, "
        "and then they invited the north wind to stay with them, and he came wrapped in furs and roared all day "
        "about the garden and blew the chimney pots down.")
SOURCE = {
    "language": "en", "edition_id": "e-1", "revision_id": "r-1",
    "content_sha256": "c" * 64, "rights": {"reader": ["preview", "read"]},
    "public_domain_evidence": True, "state": "live", "assets": [], "timing_maps": [],
    "units": [{"unit_id": "u-1", "title": "One", "paragraphs": [
        {"anchor_id": "a1", "kind": "paragraph", "text": " ".join([PRE] + LINES[:6])},
        {"anchor_id": "a2", "kind": "paragraph", "text": " ".join(LINES[6:])},
        {"anchor_id": "a3", "kind": "paragraph", "text": POST},
        {"anchor_id": "a4", "kind": "paragraph", "text": LONG}]}],
}
SCRIPT = {"length": 60, "language": "en", "hook": LINES[0], "lines": LINES, "loop_close": LINES[-1]}
CLIP = 121 / 24


class ReelStillRouteTests(unittest.TestCase):
    fake_job, wav, noise, film_ready = RoundTwo.fake_job, RoundTwo.wav, RoundTwo.noise, RoundTwo.film_ready  # fixtures only

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.d = Path(tmp.name)
        self.root = self.d / "titles" / "selfish-giant"
        self.ledger = self.d / "titles" / "allowance-ledger.json"
        self.src = self.d / "selfish-giant.json"
        self.src.write_text(json.dumps(SOURCE), encoding="utf-8")
        self.rates = self.d / "rates.json"
        self.rates.write_text(json.dumps(RATES), encoding="utf-8")

    def init_and_plan(self):
        self.assertEqual(run("init", "--pipeline", "legacy", self.src, "--root", self.root)[0], 0)
        self.assertEqual(run("plan", "--root", self.root)[0], 0)

    # --- fixtures -------------------------------------------------------------------------------
    def film_units(self):
        plan = json.loads((self.root / "plan.json").read_text())
        return [u for sc in plan["plan"]["films"][0]["scenes"]
                for u in voice_units(sc, {"description": ""}, None, "en")]

    def narrated_film(self):
        """Film 1 planned and its narration imported (one 4.25 s WAV per unit): the excerpt's parent."""
        self.film_ready(narration=False)
        units = self.film_units()

        def narr(rec, job_id, job_dir, out):
            for k, u in enumerate(units):
                self.wav(out / f"{u['unit_key']}.wav", 4.25, freq=200 + 10 * k)
        job = self.fake_job("narration", "film-01", narr)
        rec = Record.load(self.root)   # film 1 assembled (faked), so next_action moves on to the reels
        (self.root / "film" / "film-01").mkdir(parents=True)
        (self.root / "film" / "film-01" / "film-01.mp4").write_bytes(b"x")
        rec.add_artifact("film", self.root / "film" / "film-01" / "film-01.mp4", {"target": "film-01", "mode": "shots"})
        return job, units

    def span(self, units, first_text, last_text):
        keys = {u["text"]: u["unit_key"] for u in units}
        return f"{keys[first_text]}..{keys[last_text]}"

    def scripted(self, script=SCRIPT):
        path = self.d / "reel.json"
        path.write_text(json.dumps(script))
        code, out = run("reel", 1, "--root", self.root, "--script", path)
        self.assertEqual(code, 0, out)

    def excerpted(self):
        parent, units = self.narrated_film()
        self.scripted()
        code, out = run("reel", 1, "--root", self.root, "--excerpt-of", parent,
                        "--span", self.span(units, LINES[0], LINES[-1]))
        self.assertEqual(code, 0, out)
        return parent, units

    def planned(self):
        parent, units = self.excerpted()
        code, out = run("reel", 1, "--root", self.root, "--plan-shots")
        self.assertEqual(code, 0, out)
        return parent, json.loads((self.root / "reels" / "reel-1" / "shots.json").read_text())

    def picked_stills(self):
        """A recorded stills job with a 720x1280 portrait and a 1344x768 landscape still."""
        paths = {}

        def stills(rec, job_id, job_dir, out):
            for name, size in (("portrait.png", (720, 1280)), ("landscape.png", (1344, 768))):
                Image.new("RGB", size, (40, 90, 160)).save(out / name)
                rec.add_artifact("still", out / name, {"job_id": job_id})
                paths[name] = out / name
        self.fake_job("stills", "film-01", stills)
        return paths

    def still_spec(self, shots, paths, name="still-shots.json"):
        spec = self.d / name
        rows = []
        for k, sh in enumerate(shots):
            if k % 2:
                rows.append({"id": sh["id"], "source": str(paths["landscape.png"]),
                             "move": {"type": "pan", "x0": 0.2, "x1": 0.6}})
            else:
                rows.append({"id": sh["id"], "source": str(paths["portrait.png"]),
                             "move": {"type": "glide", "zoom": 0.04}})
        spec.write_text(json.dumps({"shots": rows}))
        return spec

    @staticmethod
    def fast_render(source, out, frames, move):
        """Stands in for the glide render in the assembly tests: a real 1080x1920 clip of the right length."""
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i",
                        f"color=c=0x305070:s=1080x1920:r=24", "-frames:v", str(frames),
                        "-pix_fmt", "yuv420p", str(out)], check=True)
        return {"frames": frames, "renderer": "test"}

    # --- the narration excerpt ------------------------------------------------------------------
    def test_excerpt_files_the_film_narration_as_reel_narration(self):
        parent, units = self.excerpted()
        rec = Record.load(self.root)
        narr = cli._reel_narration(rec, 1)
        self.assertIsNotNone(narr)
        self.assertNotEqual(narr["job_id"], parent)
        manifest = json.loads(narr["manifest"].read_text())
        ex = manifest["excerpt"]
        self.assertEqual(ex["parent_job_id"], parent)
        self.assertEqual(manifest["credits"], 0)
        self.assertEqual(manifest["target"], "reel-1")
        by_text = {u["text"]: u["unit_key"] for u in units}
        self.assertEqual(ex["span"], [by_text[LINES[0]], by_text[LINES[-1]]])
        reel_units = voice_units(cli._reel_scene(SCRIPT, 1), {"description": ""}, None, "en")
        self.assertEqual([x["unit_key"] for x in ex["units"]], [u["unit_key"] for u in reel_units])
        for x in ex["units"]:
            src = self.root / "narration" / parent / f"{x['parent_unit_key']}.wav"
            dst = self.root / "narration" / narr["job_id"] / f"{x['unit_key']}.wav"
            self.assertEqual(x["sha256"], sha256_file(src))
            self.assertEqual(sha256_file(dst), sha256_file(src))   # byte for byte, nothing re-generated
        job_ev = [e for e in rec.data["events"] if e["result"] == "job_target"
                  and e["detail"]["job_id"] == narr["job_id"]][0]["detail"]
        self.assertEqual(job_ev["credits"], 0)
        self.assertEqual(job_ev["excerpt_of"], parent)
        self.assertEqual(job_ev["engine"], "parler")   # the parent's engine, never a fresh generation
        acc = [e for e in rec.data["events"] if e["stage"] == "import" and e["result"] == "accepted"
               and e["detail"]["job_id"] == narr["job_id"]][0]["detail"]
        self.assertEqual(acc["actual_units"], 0)
        self.assertEqual(acc["manifest_sha256"], sha256_file(narr["manifest"]))
        # the measured excerpt plans a 60 s reel like any reel narration (13 x 4.25 s + 12 x 400 ms)
        code, out = run("reel", 1, "--root", self.root, "--plan-shots")
        self.assertEqual(code, 0, out)
        shots = json.loads((self.root / "reels" / "reel-1" / "shots.json").read_text())
        self.assertEqual(len(shots), 12)

    def test_excerpt_refusals(self):
        parent, units = self.narrated_film()
        base = ("reel", 1, "--root", self.root, "--excerpt-of", parent, "--span")
        code, out = run(*base, self.span(units, LINES[0], LINES[-1]))
        self.assertNotEqual(code, 0)
        self.assertIn("script", out)                                # no script yet
        self.scripted()
        code, out = run(*base, self.span(units, PRE, LINES[-2]))
        self.assertNotEqual(code, 0)
        self.assertIn("does not match", out)                        # the span is not the script's words
        clause = [u for u in units if LONG.startswith(u["text"]) is False and u["text"] in LONG]
        self.assertTrue(clause)                                     # the long sentence was split into clauses
        code, out = run(*base, f"{clause[0]['unit_key']}..{clause[0]['unit_key']}")
        self.assertNotEqual(code, 0)
        self.assertIn("whole sentences", out)
        code, out = run("reel", 1, "--root", self.root, "--excerpt-of", "narration-nope", "--span", "a..b")
        self.assertNotEqual(code, 0)
        self.assertIn("narration-nope", out)
        code, out = run("reel", 1, "--root", self.root, "--excerpt-of", parent, "--span", "nonsense")
        self.assertNotEqual(code, 0)
        self.assertIn("--span", out)
        stills = [j["job_id"] for j in cli._jobs(Record.load(self.root)) if j["kind"] == "stills"][0]
        code, out = run(*base[:4], "--excerpt-of", stills, "--span", self.span(units, LINES[0], LINES[-1]))
        self.assertNotEqual(code, 0)
        self.assertIn("not a film narration job", out)
        self.assertIsNone(cli._reel_narration(Record.load(self.root), 1, imported=False))
        code, out = run(*base, self.span(units, LINES[0], LINES[-1]))
        self.assertEqual(code, 0, out)
        code, out = run(*base, self.span(units, LINES[0], LINES[-1]))
        self.assertNotEqual(code, 0)
        self.assertIn("already", out)                               # one reel narration per script

    def test_sentence_end(self):
        for text in ("He came.", "উঠিল।", 'He said "go."', "কেন এসেচ?”", "What a garden!"):
            self.assertTrue(cli._ends_sentence(text), text)
        for text in ("প্রকাশ করিলাম—", "and then,", "the giant"):
            self.assertFalse(cli._ends_sentence(text), text)

    # --- the caption honours the public-site switch -------------------------------------------------
    def test_reel_caption_hides_the_website_while_the_switch_is_off(self):
        from eav import site
        self.narrated_film()
        doc = {"website_public": False, "site": "https://theearnalism.com", "address": "theearnalism.com",
               "brand": "Earnalism", "hidden_tags": ["#theearnalism"]}
        hidden, public = self.d / "hidden.json", self.d / "public.json"
        hidden.write_text(json.dumps(doc))
        public.write_text(json.dumps(dict(doc, website_public=True)))
        path = self.d / "reel.json"
        path.write_text(json.dumps(SCRIPT))
        caption = self.root / "reels" / "reel-1" / "caption.txt"
        with mock.patch.object(site, "CONTRACT", hidden):
            code, out = run("reel", 1, "--root", self.root, "--script", path, "--hashtags", "oscarwilde")
        self.assertEqual(code, 0, out)
        text = caption.read_text()
        self.assertNotIn("#theearnalism", text)
        self.assertNotIn("earnalism.com", text)
        self.assertIn("#earnalism #learnalism #oscarwilde", text)
        self.assertTrue(text.rstrip().endswith("AI-generated visuals and narration."))
        rec = Record.load(self.root)
        art = [a for a in rec.data["artifacts"] if a["kind"] == "caption"][-1]
        self.assertEqual(art["sha256"], sha256_file(caption))
        with mock.patch.object(site, "CONTRACT", public):   # at the website launch the tag comes back
            code, out = run("reel", 2, "--root", self.root, "--script", path)
        self.assertEqual(code, 0, out)
        self.assertIn("#theearnalism", (self.root / "reels" / "reel-2" / "caption.txt").read_text())
        bad = dict(SCRIPT, lines=SCRIPT["lines"][:-1] + ["Read more at theearnalism.com today."],
                   loop_close="Read more at theearnalism.com today.")
        path.write_text(json.dumps(bad))
        with mock.patch.object(site, "CONTRACT", hidden):
            code, out = run("reel", 3, "--root", self.root, "--script", path)
        self.assertNotEqual(code, 0)
        self.assertIn("website", out)
        self.assertFalse((self.root / "reels" / "reel-3" / "caption.txt").exists())

    # --- reel shots rendered from recorded stills ----------------------------------------------------
    def test_still_shots_render_record_and_assemble(self):
        parent, shots = self.planned()
        paths = self.picked_stills()
        spec = self.still_spec(shots, paths)
        with mock.patch.object(cli, "_render_reel_still", side_effect=self.fast_render) as render:
            code, out = run("reel", 1, "--root", self.root, "--still-shots", spec)
        self.assertEqual(code, 0, out)
        self.assertEqual(render.call_count, 12)
        self.assertTrue(all(c.args[2] == 121 for c in render.call_args_list))
        rec = Record.load(self.root)
        arts = [a for a in rec.data["artifacts"] if a["kind"] == "reel_clip"]
        self.assertEqual(len(arts), 12)
        for a in arts:
            m = a["meta"]
            self.assertEqual(m["job_kind"], "reel_still")   # never "reel_clips": nothing came from Wan
            self.assertNotIn("archive_sha256", m)
            self.assertFalse(m["generated_motion"])
            self.assertIn(m["source"]["path"], ("stills/" + Path(paths["portrait.png"]).parent.name + "/portrait.png",
                                                "stills/" + Path(paths["landscape.png"]).parent.name + "/landscape.png"))
            self.assertEqual(m["source"]["sha256"], sha256_file(self.root / m["source"]["path"]))
            self.assertEqual(m["source"]["artifact_kind"], "still")
            self.assertEqual(m["narration_job_id"], cli._reel_narration(rec, 1)["job_id"])
        self.assertEqual({a["meta"]["move"]["type"] for a in arts}, {"glide", "pan"})
        covered = cli._covered(rec, 1, cli._plan_event(rec, 1)[0])
        self.assertEqual(sorted(covered), sorted(sh["id"] for sh in shots))
        nxt = cli.next_action(self.root)
        self.assertIn("--score", nxt)
        self.assertNotIn("job stills", nxt)
        bed = self.d / "bed.wav"
        self.noise(bed, 70)
        code, out = run("reel", 1, "--root", self.root, "--score", bed, "--score-route", "vcsl")
        self.assertEqual(code, 0, out)
        reel_art = [a for a in Record.load(self.root).data["artifacts"] if a["kind"] == "reel"][-1]
        self.assertEqual(reel_art["meta"]["clips"], 12)
        self.assertEqual(reel_art["meta"]["clip_jobs"], [arts[0]["meta"]["job_id"]])
        self.assertEqual(reel_art["meta"]["picture"], "reel_still")
        self.assertGreaterEqual(reel_art["meta"]["seconds"], 60.05)

    def test_still_shots_refusals(self):
        parent, shots = self.planned()
        paths = self.picked_stills()
        base = ("reel", 1, "--root", self.root, "--still-shots")

        def spec(rows, name):
            p = self.d / name
            p.write_text(json.dumps({"shots": rows}))
            return p
        glide_ = {"type": "glide", "zoom": 0.04}
        pan = {"type": "pan", "x0": 0, "x1": 1}
        stray = self.root / "stray.png"
        Image.new("RGB", (720, 1280)).save(stray)
        cases = [
            ([{"id": "shot-99", "source": str(paths["portrait.png"]), "move": glide_}], "not planned"),
            ([{"id": "shot-01", "source": str(stray), "move": glide_}], "not a recorded artifact"),
            ([{"id": "shot-01", "source": str(paths["landscape.png"]), "move": glide_}], "9:16"),
            ([{"id": "shot-01", "source": str(paths["portrait.png"]), "move": pan}], "landscape"),
            ([{"id": "shot-01", "source": str(paths["portrait.png"]), "move": {"type": "wobble"}}], "glide or pan"),
            ([{"id": "shot-01", "source": str(paths["portrait.png"]), "move": glide_}] * 2, "twice"),
        ]
        with mock.patch.object(cli, "_render_reel_still", side_effect=self.fast_render):
            for k, (rows, why) in enumerate(cases):
                code, out = run(*base, spec(rows, f"bad{k}.json"))
                self.assertNotEqual(code, 0, why)
                self.assertIn(why, out)
            self.assertFalse([a for a in Record.load(self.root).data["artifacts"] if a["kind"] == "reel_clip"])
            ok = spec([{"id": "shot-01", "source": str(paths["portrait.png"]), "move": glide_}], "ok.json")
            self.assertEqual(run(*base, ok)[0], 0)
            code, out = run(*base, ok)
            self.assertNotEqual(code, 0)
            self.assertIn("--replace", out)                            # a re-render is explicit
            code, out = run(*base, ok, "--replace")
            self.assertEqual(code, 0, out)
            ev = [e for e in Record.load(self.root).data["events"] if e["result"] == "still_clips"][-1]
            self.assertEqual(list(ev["detail"]["replaces"]), ["shot-01"])
            Image.new("RGB", (720, 1280), (1, 2, 3)).save(paths["portrait.png"])   # the pick changed on disk
            code, out = run(*base, ok, "--replace")
            self.assertNotEqual(code, 0)
            self.assertIn("sha256", out)
        # a Wan batch can no longer claim a shot the still route holds
        stills = self.fake_job("stills", "reel-1", lambda rec, jid, jd, out: [
            Image.new("RGB", (64, 112)).save(out / f"{sh['id']}.png") for sh in shots])
        self.rates.write_text(json.dumps({**RATES, "reel_clips": {"clip_s": 500.0, "units_per_hour": 1.94,
                                                                  "steps": 24}}))
        clips = self.d / "clips.json"
        clips.write_text(json.dumps({"art_dir": str(self.root / "stills" / stills),
                                     "prior_attempt_evidence": {"scope": "test only"},
                                     "shots": [{"id": "shot-01", "image": "shot-01.png", "seed": 1,
                                                "prompt": "The lamp flame flickers; camera locked-off."}]}))
        code, out = run("job", "reel_clips", "--reel", 1, "--root", self.root, "--rates", self.rates,
                        "--spec", clips)
        self.assertNotEqual(code, 0)
        self.assertIn("already", out)

    def test_still_render_is_real_1080x1920(self):
        """Two shots rendered for real: a flat portrait glide and a 9:16 pan window, 121 frames each."""
        parent, shots = self.planned()
        paths = self.picked_stills()
        spec = self.still_spec(shots[:2], paths)
        code, out = run("reel", 1, "--root", self.root, "--still-shots", spec)
        self.assertEqual(code, 0, out)
        for a in [a for a in Record.load(self.root).data["artifacts"] if a["kind"] == "reel_clip"]:
            r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-count_frames",
                                "-show_entries", "stream=width,height,nb_read_frames", "-of", "json",
                                str(self.root / a["path"])], check=True, capture_output=True, text=True)
            s = json.loads(r.stdout)["streams"][0]
            self.assertEqual((int(s["width"]), int(s["height"]), int(s["nb_read_frames"])), (1080, 1920, 121))
            self.assertEqual(a["meta"]["renderer"],
                             {"glide": "eav.glide.render", "pan": "eav.glide.pan_window"}[a["meta"]["move"]["type"]])


if __name__ == "__main__":
    unittest.main()


class ExcerptHeadEdgeTests(unittest.TestCase):
    """A reel's first word must land within cli.HOOK_ONSET_MAX_S, as qc measures it (qc.speech_onset at -40 dBFS).
    take_track's head edge kept everything above passages.EDGE_DB (-50 dBFS), so a quiet breath before the word
    (-45 dBFS) stayed in and the hook started 0.37 s late (Thakurda reel-2, 12 Dec 2026)."""

    def _track(self, head_db=None):
        import numpy as np
        from eav import jobunits, qc, retime
        sr = retime.SR
        with tempfile.TemporaryDirectory() as td:
            d = Path(td)
            breath = (10 ** (-45 / 20)) * np.sin(np.arange(int(0.34 * sr)) * 2 * np.pi * 180 / sr)
            word = 0.3 * np.sin(np.arange(int(1.0 * sr)) * 2 * np.pi * 220 / sr)
            retime.write(d / "u-001.wav", np.concatenate([np.zeros(int(0.2 * sr)), breath, word]).astype(np.float32))
            out = d / "track.wav"
            kw = {} if head_db is None else {"head_db": head_db}
            jobunits.take_track([{"unit_key": "u-001"}], {"u-001": {"edges": {"head": True, "tail": True}}},
                                d, out, {"dbfs": -70.0}, **kw)
            return qc.speech_onset(out)

    def test_default_head_edge_keeps_the_quiet_breath(self):
        self.assertGreater(self._track(), 0.3)

    def test_reel_head_edge_cuts_to_the_qc_onset(self):
        from eav import qc
        onset = self._track(head_db=cli.REEL_HEAD_DB)
        self.assertLessEqual(onset, cli.HOOK_ONSET_MAX_S)
        self.assertEqual(cli.REEL_HEAD_DB, qc.speech_onset.__defaults__[0])
