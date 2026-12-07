"""The hosted-clip route (owner approval 7 Dec 2026): `eav import-hosted`, its terms, credit caps, sizes and gates.
Synthetic ffmpeg clips only: no network, no provider call."""
import hashlib
import json
import os
import re
import subprocess
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest import mock

from eav import cli, film, hosted, langedit, shotplan
from eav.record import Record
from tests import test_adopt, test_cli

run = test_cli.run
MODEL = "minimax-h3"
NOW = datetime(2026, 12, 7, 6, 0, tzinfo=timezone.utc)       # the injected import clock (hosted._now)
APPROVAL = "route approved by the owner in chat 7 Dec 2026 (design note hosted-clip route)"


def sha(path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def lavfi(path, src="testsrc2", size="1344x768", fps=24, seconds=8.0, vf="null"):
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", f"{src}=s={size}:r={fps}:d={seconds}",
                    "-vf", vf, "-pix_fmt", "yuv420p", str(path)], check=True)


def first_frame(clip, out):
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(clip), "-frames:v", "1", str(out)], check=True)
    return Path(out).read_bytes()


def filled_terms(path, models=("minimax-h3", "veo-3.1-lite", "veo-3.1-fast"), **over):
    """A tmp copy of the shipped terms record with the named models filled in (the shipped file is never touched)."""
    doc = json.loads(hosted.TERMS_PATH.read_text(encoding="utf-8"))
    for m in models:
        doc["models"][m].update(terms_version="TEST-terms-v1", read_on="2026-12-07", read_by="test owner",
                                commercial_use=True, **over)
    Path(path).write_text(json.dumps(doc), encoding="utf-8")
    return path


class HostedTests(unittest.TestCase):
    setUp0 = test_cli.CliTests.setUp
    init_and_plan = test_cli.CliTests.init_and_plan
    imported = test_adopt.AdoptTests.imported

    def setUp(self):
        self.setUp0()
        self.init_and_plan()
        self.sid = json.loads((self.root / "plan.json").read_text())["plan"]["films"][0]["scenes"][0]["scene_id"]
        self.clip = self.d / "clips" / "s1.mp4"
        self.clip.parent.mkdir()
        lavfi(self.clip)
        self.still = first_frame(self.clip, self.d / "start.png")
        self.approve()
        stills_job = self.imported("stills", {f"{self.sid}-1--c1.png": self.still}, {"items": []},
                                   model={"repo": test_adopt.FLUX})
        (self.d / "adopt.json").write_text(json.dumps({"scene": self.sid, "stills": {
            f"{self.sid}-1": {"job": stills_job, "file": f"{self.sid}-1--c1.png"}}}), encoding="utf-8")
        self.assertEqual(run("adopt", "--root", self.root, "--spec", self.d / "adopt.json")[0], 0)   # the start still
        self.terms = filled_terms(self.d / "terms.json")
        self.credits = self.ledger.with_name(self.ledger.stem + ".hosted-credits.json")
        self.spec = self.d / "hosted.json"

    # ------------------------------------------------------------------ fixtures
    def approve(self, hosted_shot=True):
        """Scene 1: shot 1 a hosted shot (1344x768) and shot 2 a glide; approved through the ordinary plan approval."""
        plan = json.loads((self.root / "plan.json").read_text())
        sc = plan["plan"]["films"][0]["scenes"][0]
        clauses = [c.strip() for c in re.split(r"(?<=[.])\s+|\n\n", sc["text"]) if c.strip()]
        k = len(clauses)
        spans = [(i * 5.5 / (k - 1) + (0.3 if i else 0.0), (i + 1) * 5.5 / (k - 1)) for i in range(k - 1)] + [(6.2, 11.5)]
        timing = [{"start": round(a, 3), "end": round(b, 3), "text": t} for (a, b), t in zip(spans, clauses)]
        shot = lambda b, tr, **kw: {"beats": b, "subject": "a room", "framing": "wide", "layer": "present",
                                    "transition_in": tr, "bible_refs": [], "sound": {"sfx": [], "music": None}, **kw}
        cam = {"move": "push", "zoom": 0.08, "pan_x": 0, "ease": "both"}
        first = shot([0, k - 2], "cut", motion="hosted", hosted_res="1344x768") if hosted_shot else \
            shot([0, k - 2], "cut", motion="glide", camera=cam)
        inp = {"spine": "s", "fidelity": "f", "motifs": ["m"], "timing": timing, "peak": {"shot": 2, "at": 9.0},
               "shots": [first, shot([k - 1, k - 1], "dissolve", motion="glide", camera=cam, plants=[1])]}
        fdir = self.root / "film" / "film-01"
        paths = shotplan.paths(fdir, sc["scene_id"])
        paths["dir"].mkdir(parents=True, exist_ok=True)
        paths["input"].write_text(json.dumps(inp), encoding="utf-8")
        sp = shotplan.plan({**inp, "scene_id": sc["scene_id"], "text": sc["text"]}, timing, {"characters": {}})
        shotplan.write(fdir, shotplan.approve(sp, "claude", "reviewer", input_sha256=shotplan.input_sha256(paths["input"])))
        self.sp = sp

    def entry(self, **over):
        e = {"shot": 1, "provider": "vidIQ", "model": MODEL, "resolution": "768p", "prompt": "the room, a slow push",
             "start_still_sha256": hashlib.sha256(self.still).hexdigest(), "job_id": "job_test-0001", "credits": 20,
             "file": "clips/s1.mp4", "sha256": sha(self.clip), "retrieved_at": "2026-12-07T05:00:00Z"}
        return {**e, **over}

    def write_spec(self, *entries, **top):
        self.spec.write_text(json.dumps({"schema": hosted.SPEC_SCHEMA, "scene": self.sid,
                                         "clips": list(entries) or [self.entry()], **top}), encoding="utf-8")

    def go(self, terms=True, now=NOW, **extra):
        """import-hosted with the tmp terms filled in (terms=True), the shipped (null) ones (False) or a given path,
        at the injected clock `now` (the month bucket and the "not in the future" check read it)."""
        path = self.terms if terms is True else (hosted.TERMS_PATH if terms is False else terms)
        with mock.patch.object(hosted, "TERMS_PATH", Path(path)), mock.patch.object(hosted, "_now", lambda: now):
            return run("import-hosted", "--root", self.root, "--spec", self.spec)

    def seed(self, rows):
        hosted.Credits(__import__("eav.budget", fromlist=["x"]).Ledger(self.ledger)).append(rows)

    def row(self, credits, job, title="selfish-giant", film_t="film-01", month="2026-12"):
        return {"at": "2026-12-01T00:00:00+00:00", "month": month, "title": title, "film": film_t, "scene": "x", "shot": 1,
                "key": "x", "job_id": job, "credits": credits, "model": MODEL, "clip_sha256": "0" * 64}

    def untouched(self):
        self.assertFalse(self.credits.exists() and json.loads(self.credits.read_text())["rows"])
        self.assertFalse([j for j in cli._jobs(Record.load(self.root)) if j["adopted"] and j["kind"] == "film_clips"])
        self.assertFalse((self.root / "decisions.jsonl").exists())

    # ------------------------------------------------------------------ terms
    def test_shipped_terms_are_null_and_nothing_hosted_imports(self):
        doc = json.loads(hosted.TERMS_PATH.read_text(encoding="utf-8"))
        self.assertEqual(doc["schema"], "eav.hosted-terms/1")
        self.assertEqual(sorted(doc["models"]), ["minimax-h3", "veo-3.1-fast", "veo-3.1-lite"])
        # the owner accepted the Veo terms in chat on 7 Dec 2026 (recorded); MiniMax H3's stay null until the owner reads them
        for m, row in doc["models"].items():
            if m.startswith("veo-"):
                self.assertIs(row["commercial_use"], True, m)
                self.assertFalse(hosted.terms_problems(m), m)
            else:
                self.assertEqual([row[k] for k in ("terms_version", "read_on", "read_by", "commercial_use")], [None] * 4, m)
                self.assertTrue(hosted.terms_problems(m))
        self.write_spec()
        code, out = self.go(terms=False)
        self.assertEqual(code, 2, out)
        self.assertIn("terms of minimax-h3 are not recorded", out)
        self.untouched()

    def test_missing_model_entry_or_blank_field_or_commercial_false_refuse(self):
        self.write_spec()
        doc = json.loads(self.terms.read_text())
        del doc["models"][MODEL]
        gone = self.d / "gone.json"
        gone.write_text(json.dumps(doc))
        self.assertIn("has no entry for minimax-h3", self.go(terms=gone)[1])
        for field, value, why in (("read_by", "  ", "read_by is not recorded"), ("read_on", "yesterday", "not a date"),
                                  ("commercial_use", False, "do not allow commercial use"),
                                  ("commercial_use", None, "commercial_use is not recorded")):
            doc = json.loads(self.terms.read_text())
            doc["models"][MODEL][field] = value
            bad = self.d / "bad.json"
            bad.write_text(json.dumps(doc))
            code, out = self.go(terms=bad)
            self.assertEqual(code, 2, out)
            self.assertIn(why, out)
        self.assertEqual(self.go(terms=self.d / "nope.json")[0], 2)         # an unreadable record refuses too
        self.untouched()

    def test_a_model_off_the_allowed_list_or_at_the_wrong_resolution_is_refused(self):
        for over, why in (({"model": "veo-3.1"}, "not allowed"), ({"model": "kling-2"}, "not allowed"),
                          ({"provider": "runway"}, "provider"), ({"resolution": "1080p"}, "allowed only at 768p"),
                          ({"model": "veo-3.1-fast", "resolution": "720p"}, "wants hosted_res 1344x768")):
            self.write_spec(self.entry(**over))
            code, out = self.go()
            self.assertEqual(code, 2, (over, out))
            self.assertIn(why, out)
        self.untouched()

    # ------------------------------------------------------------------ the end-to-end import
    def test_filled_terms_import_end_to_end_with_receipt_ledger_decision_and_render(self):
        self.write_spec()
        code, out = self.go()
        self.assertEqual(code, 0, out)
        self.assertIn("dollar check unchecked", out)
        rec = Record.load(self.root)
        job = next(j for j in cli._jobs(rec) if j["adopted"] and j["kind"] == "film_clips")
        doc = json.loads(job["adoption"].read_text())
        key = f"{self.sid}-1h"
        r = doc["binding"]["hosted"]["1"]
        self.assertEqual((r["model"], r["vidiq_job_id"], r["credits"], r["key"]), (MODEL, "job_test-0001", 20, key))
        self.assertEqual(r["source"], {"size": "1344x768", "frames": 192, "fps": 24.0, "seconds": 8.0})
        g = r["geometry"]                                                     # pure scale, then only the overscan crop
        self.assertEqual((g["scale_factor"], g["scaled_size"], g["crop_px_each_side"]),
                         (1.5, [2016, 1152], {"x": 48, "y": 36}))
        self.assertEqual(r["terms"]["terms_version"], "TEST-terms-v1")
        self.assertTrue(r["gates"]["drift"]["pass"] and r["gates"]["face"]["pass"])
        self.assertEqual(doc["binding"]["clips"]["1"]["licence"]["licence"], "hosted-terms")
        self.assertEqual(doc["spent_cu"], 0)
        self.assertEqual(doc["hosted"]["caps"]["usd"]["checked"], False)
        copy = self.root / "film_clips" / job["job_id"] / "clips" / f"{key}.mp4"
        self.assertEqual(sha(copy), sha(self.clip))                           # the same bytes, as a Wan clip is placed
        self.assertTrue(copy.with_name(f"{key}.motion.json").is_file())       # the motion gate ran on adoption
        rows = json.loads(self.credits.read_text())["rows"]
        self.assertEqual([(x["job_id"], x["credits"], x["month"], x["film"], x["adoption_job"]) for x in rows],
                         [("job_test-0001", 20, "2026-12", "film-01", job["job_id"])])
        dec = [json.loads(x) for x in (self.root / "decisions.jsonl").read_text().splitlines()]
        self.assertEqual((len(dec), dec[0]["kind"], dec[0]["scene"]), (1, "hosted", self.sid))
        self.assertIn("20 vidIQ credits", dec[0]["what"])
        self.assertIn("unchecked", dec[0]["what"])
        self.assertEqual(dec[0]["authority"], APPROVAL)                       # I3: facts only, no manufactured quote
        self.assertNotIn("owner_quote", json.dumps(dec[0]))
        for fact in ("job_test-0001", MODEL, "TEST-terms-v1", "test owner", "2026-12-07", self.sid + "-1h", sha(self.clip)):
            self.assertIn(fact, json.dumps(dec[0]), fact)
        # the film reads it through the ordinary clip path
        items = cli._film_clip_items(rec, "film-01")
        self.assertEqual(film.pick_wan_clips([c["item"] for c in items.values()], self.sid, 1), [key])
        shot = next(s for s in shotplan.require_approved(self.root / "film" / "film-01", self.sid)["shots"] if s["n"] == 1)
        assets = cli._shot_assets(rec, "film-01", self.sid, shot, items, {}, self.d / "stills")
        self.assertEqual(assets, {"clips": [copy]})
        out = film.render_shot({**shot, "seconds": 5.0}, assets, self.d / "cache")
        p = film.probe_clip(out)
        self.assertEqual((p["width"], p["height"], p["frames"]), (1920, 1080, 120))
        # ... and the face-gate media of the cut list the hosted clip like a Wan take
        media = cli._shot_face_media(rec, "film-01", self.sid, shot, assets, {})
        self.assertEqual([(m["kind"], m["key"]) for m in media], [("clip", key)])
        # idempotent: the same import changes nothing and counts nothing twice
        before = self.credits.read_bytes()
        code, out = self.go()
        self.assertEqual(code, 0, out)
        self.assertIn("Already imported", out)
        self.assertEqual(self.credits.read_bytes(), before)

    def test_hosted_clip_is_not_adoptable_by_the_adopt_command_and_not_a_derived_language_media(self):
        (self.d / "adopt2.json").write_text(json.dumps({"scene": self.sid, "sources": {}, "clips": {
            "1": {"job": "x", "takes": [f"{self.sid}-1a"]}}}))
        code, out = run("adopt", "--root", self.root, "--spec", self.d / "adopt2.json")
        self.assertEqual(code, 2, out)
        self.assertIn("import-hosted", out)
        with self.assertRaises(langedit.MissingMedia) as e:
            langedit.parent_media(Record.load(self.root), 1, self.sid)
        self.assertIn("hosted", str(e.exception))

    # ------------------------------------------------------------------ hash, size, length, fps
    def test_hash_mismatch_is_refused(self):
        self.write_spec(self.entry(sha256="0" * 64))
        code, out = self.go()
        self.assertEqual(code, 2, out)
        self.assertIn("not the clip the spec names", out)
        self.untouched()

    def test_a_clip_changed_after_the_spec_was_written_is_refused(self):
        self.write_spec()
        lavfi(self.clip, src="testsrc", seconds=8.0)
        self.assertIn("not the clip the spec names", self.go()[1])
        self.untouched()

    def test_wrong_size_or_aspect_is_refused(self):
        for size in ("1280x720", "1024x768", "1920x1080", "1344x752"):
            odd = self.d / "clips" / f"odd-{size}.mp4"
            lavfi(odd, size=size)
            self.write_spec(self.entry(file=f"clips/{odd.name}", sha256=sha(odd)))
            code, out = self.go()
            self.assertEqual(code, 2, (size, out))
            self.assertIn(f"is {size}, not the 1344x768", out)
        self.untouched()

    def test_a_clip_shorter_than_its_shot_is_refused_never_frozen_or_looped(self):
        short = self.d / "clips" / "short.mp4"
        lavfi(short, seconds=3.0)
        self.write_spec(self.entry(file="clips/short.mp4", sha256=sha(short)))
        code, out = self.go()
        self.assertEqual(code, 2, out)
        self.assertIn("never frozen, looped or slowed", out)
        self.untouched()
        # the render refuses it too, whatever the record says
        with self.assertRaises(ValueError) as e:
            film.render_shot({**self.sp["shots"][0], "seconds": 5.0}, {"clips": [short]}, self.d / "cache")
        self.assertIn("never freezes, loops or slows", str(e.exception))

    def test_fps_is_measured_not_assumed(self):
        slow = self.d / "clips" / "slow.mp4"
        lavfi(slow, fps=12, seconds=8.0)
        self.write_spec(self.entry(file="clips/slow.mp4", sha256=sha(slow)))
        code, out = self.go()
        self.assertEqual(code, 2, out)
        self.assertIn("12 fps", out)
        fast = self.d / "clips" / "fast.mp4"                                   # 30 fps: covers by its measured rate
        lavfi(fast, fps=30, seconds=8.0)
        self.write_spec(self.entry(file="clips/fast.mp4", sha256=sha(fast),
                                   start_still_sha256=hashlib.sha256(self.still).hexdigest()))
        code, out = self.go()
        self.assertEqual(code, 0, out)
        r = json.loads(next(j for j in cli._jobs(Record.load(self.root)) if j["adopted"]
                            and j["kind"] == "film_clips")["adoption"].read_text())["binding"]["hosted"]["1"]
        self.assertEqual((r["source"]["fps"], r["source"]["frames"], r["film_frames_covered"]), (30.0, 240, 192))
        self.assertEqual(film.frames_at_film_rate(240, 30.0), 192)

    # ------------------------------------------------------------------ caps
    def test_over_the_film_cap_is_refused(self):
        cap = hosted.FILM_CREDIT_CAP
        self.seed([self.row(cap - 20, "job_old")])
        self.write_spec()                                                       # cap - 20 + 20 = the cap holds
        self.assertEqual(self.go()[0], 0)
        self.seed([self.row(1, "job_one")])                                    # now cap + 1 would be over: a fresh clip refused
        other = self.d / "clips" / "two.mp4"
        lavfi(other, seconds=8.5)
        self.write_spec(self.entry(file="clips/two.mp4", sha256=sha(other), job_id="job_test-0002", credits=20,
                                   key=f"{self.sid}-1x"))
        before = self.credits.read_bytes()
        code, out = self.go()
        self.assertEqual(code, 2, out)
        self.assertIn(f"over the {cap} per film", out)
        self.assertEqual(self.credits.read_bytes(), before)

    def test_over_the_film_cap_in_one_import_is_refused_and_nothing_is_written(self):
        cap = hosted.FILM_CREDIT_CAP
        self.seed([self.row(cap - 10, "job_old")])
        self.write_spec()                                                       # cap - 10 + 20 = cap + 10
        code, out = self.go()
        self.assertEqual(code, 2, out)
        self.assertIn(f"{cap + 10} hosted credits", out)
        self.assertIn(f"over the {cap} per film", out)
        self.assertEqual(len(json.loads(self.credits.read_text())["rows"]), 1)
        self.assertFalse([j for j in cli._jobs(Record.load(self.root)) if j["adopted"] and j["kind"] == "film_clips"])
        self.assertFalse((self.root / "decisions.jsonl").exists())

    def test_over_the_month_cap_is_refused_across_titles(self):
        self.seed([self.row(900, f"job_a{i}", title=f"other-{i}", film_t="film-01") for i in range(3)]
                  + [self.row(890, "job_b", title="other-4")])                  # 3,590 in December across other titles
        self.write_spec()
        code, out = self.go()
        self.assertEqual(code, 2, out)
        self.assertIn("2026-12 would hold 3610 hosted credits across all titles", out)
        self.assertIn("over the 3600 per month", out)
        self.assertNotIn("job_test-0001", self.credits.read_text())

    def test_month_bucket_is_the_import_clock_never_the_spec(self):
        """I1: 3,600 already this month: a backdated retrieved_at (an audit value only) does not escape the cap."""
        self.seed([self.row(900, f"job_a{i}", title=f"other-{i}") for i in range(4)])
        for stamp in ("2020-01-01T00:00:00Z", "2026-11-30T23:00:00Z", "2026-12-07T05:00:00Z"):
            self.write_spec(self.entry(retrieved_at=stamp))
            code, out = self.go()
            self.assertEqual(code, 2, (stamp, out))
            self.assertIn("2026-12 would hold 3620 hosted credits", out)
        self.write_spec(self.entry(retrieved_at="2999-01-01T00:00:00Z"))      # the audit value is still not the future
        code, out = self.go()
        self.assertEqual(code, 2, out)
        self.assertIn("in the future", out)
        self.write_spec(self.entry(retrieved_at="2020-01-01T00:00:00Z"))      # the next month starts a new bucket
        self.assertEqual(self.go(now=datetime(2027, 1, 2, tzinfo=timezone.utc))[0], 0)
        self.assertEqual(json.loads(self.credits.read_text())["rows"][-1]["month"], "2027-01")

    def test_a_vidiq_job_is_counted_once(self):
        self.seed([self.row(20, "job_test-0001")])
        self.write_spec()
        code, out = self.go()
        self.assertEqual(code, 2, out)
        self.assertIn("already on the hosted credit ledger", out)

    def test_dollar_cap_is_unchecked_without_the_owners_rate_and_hard_with_it(self):
        self.write_spec()
        policy = self.d / "policy.json"
        policy.write_text(json.dumps({"schema": hosted.POLICY_SCHEMA, "usd_per_credit": 1.0}))
        with mock.patch.object(hosted, "POLICY_PATH", policy):                  # 20 credits at US$1 = US$20 > US$10
            code, out = self.go()
        self.assertEqual(code, 2, out)
        self.assertIn("over the US$10 per title", out)
        self.untouched()
        self.assertIsNone(hosted.usd_per_credit())                               # the shipped policy has no rate
        policy.write_text(json.dumps({"schema": hosted.POLICY_SCHEMA, "usd_per_credit": 0.25}))
        with mock.patch.object(hosted, "POLICY_PATH", policy):
            code, out = self.go()
        self.assertEqual(code, 0, out)
        self.assertIn("US$5 of US$10", out)

    # ------------------------------------------------------------------ the plan's approval
    def test_hosted_motion_must_be_in_the_approved_plan(self):
        self.write_spec()
        f = shotplan.paths(self.root / "film" / "film-01", self.sid)["plan"]
        sp = json.loads(f.read_text())
        sp.pop("approved")
        f.write_text(json.dumps(sp))
        code, out = self.go()
        self.assertEqual(code, 2, out)
        self.assertIn("not approved", out)
        self.untouched()
        sp = json.loads(f.read_text())                                          # approved, then hand-edited: a glide made hosted
        self.approve(hosted_shot=False)
        g = json.loads(f.read_text())
        g["shots"][0]["motion"], g["shots"][0]["hosted_res"] = "hosted", "1344x768"
        g["shots"][0].pop("camera", None)
        f.write_text(json.dumps(g))
        code, out = self.go()
        self.assertEqual(code, 2, out)
        self.assertTrue("hosted" in out and "approval" in out, out)
        self.untouched()

    def test_a_clip_for_a_shot_that_is_not_hosted_in_the_approved_plan_is_refused_for_that_reason(self):
        self.write_spec(self.entry(shot=2))                                     # shot 2 is a glide in the approved plan
        code, out = self.go()
        self.assertEqual(code, 2, out)
        self.assertIn("not a hosted shot of the approved plan", out)
        self.assertNotIn("hosted_res", out)                                     # not a downstream size refusal
        self.write_spec(self.entry(shot=7))
        self.assertIn("not a hosted shot of the approved plan", self.go()[1])
        self.untouched()

    def test_the_start_still_must_be_the_pickd_still(self):
        self.write_spec(self.entry(start_still_sha256="a" * 64))
        code, out = self.go()
        self.assertEqual(code, 2, out)
        self.assertIn("is not the picked still", out)
        self.untouched()

    # ------------------------------------------------------------------ gates
    def test_a_stuttering_clip_still_fails_the_motion_gate_and_takes_its_credits_back(self):
        bad = self.d / "clips" / "frozen.mp4"                                   # 18 fps made 24 fps: every 4th frame repeats
        lavfi(bad, fps=18, seconds=8.0, vf="fps=24")
        self.write_spec(self.entry(file="clips/frozen.mp4", sha256=sha(bad)))
        code, out = self.go()
        self.assertEqual(code, 2, out)
        self.assertIn("motion gate", out)
        self.assertEqual(json.loads(self.credits.read_text())["rows"], [])      # counted, then taken back
        self.assertFalse([j for j in cli._jobs(Record.load(self.root)) if j["adopted"] and j["kind"] == "film_clips"])
        self.assertFalse((self.root / "decisions.jsonl").exists())

    def test_a_clip_that_drifts_from_its_start_still_is_held_unless_a_reason_is_recorded(self):
        other = self.d / "clips" / "drift.mp4"
        lavfi(other, vf="negate")
        self.write_spec(self.entry(file="clips/drift.mp4", sha256=sha(other)))
        code, out = self.go()
        self.assertEqual(code, 2, out)
        self.assertIn("drifted from its start still", out)
        self.untouched()
        (self.root / "picks").mkdir(exist_ok=True)
        (self.root / "picks" / "gate-overrides.json").write_text(json.dumps({f"drift:{self.sid}-1h": "owner looked"}))
        code, out = self.go()
        self.assertEqual(code, 0, out)
        doc = json.loads(next(j for j in cli._jobs(Record.load(self.root)) if j["adopted"]
                              and j["kind"] == "film_clips")["adoption"].read_text())
        self.assertEqual(doc["binding"]["hosted"]["1"]["gates"]["drift"]["override"], "owner looked")

    def test_expect_no_face_is_passed_to_the_face_gate_and_must_agree_with_the_plan(self):
        seen = {}
        real = hosted.film  # noqa: F841  (the gate is the real facegate; only its arguments are observed)
        from eav import facegate
        orig = facegate.gate

        def spy(path, out_dir=None, **kw):
            seen.update(kw)
            return orig(path, out_dir, **kw)
        self.write_spec(self.entry(expect_no_face=True))
        with mock.patch.object(facegate, "gate", spy):
            code, out = self.go()
        self.assertEqual(code, 0, out)
        self.assertEqual((seen["expect_no_face"], seen["expect_face"]), (True, False))

    def test_face_gate_failure_holds_the_clip(self):
        from eav import facegate
        failing = {"pass": False, "needs_review": False, "notes": ["FAIL face found: 3 of 5"], "expect_face": False,
                   "expect_no_face": True, "faces_found": 3}
        self.write_spec(self.entry(expect_no_face=True))
        with mock.patch.object(facegate, "gate", lambda *a, **k: dict(failing)):
            code, out = self.go()
        self.assertEqual(code, 2, out)
        self.assertIn("failed the face gate", out)
        self.assertIn(f"faces:{self.sid}-1h", out)
        self.untouched()


    # ------------------------------------------------------------------ fix round
    def stored(self):
        rec = Record.load(self.root)
        job = next(j for j in cli._jobs(rec) if j["adopted"] and j["kind"] == "film_clips")
        return rec, self.root / "film_clips" / job["job_id"] / "clips" / f"{self.sid}-1h.mp4"

    def assets(self, rec):
        shot = next(s for s in shotplan.require_approved(self.root / "film" / "film-01", self.sid)["shots"] if s["n"] == 1)
        return cli._shot_assets(rec, "film-01", self.sid, shot, cli._film_clip_items(rec, "film-01"), {}, self.d / "stills")

    def test_the_stored_clip_is_a_copy_and_film_rehashes_it_against_the_adoption(self):
        """I2: no hard link to the spec's file; an edit of either file after import cannot reach a film unnoticed."""
        self.write_spec()
        self.assertEqual(self.go()[0], 0)
        rec, copy = self.stored()
        self.assertNotEqual(os.stat(copy).st_ino, os.stat(self.clip).st_ino)
        self.assertEqual(os.stat(copy).st_nlink, 1)
        original = self.clip.read_bytes()
        with open(self.clip, "r+b") as f:                                        # edit the original in place
            f.seek(2000)
            f.write(b"\0" * 64)
        self.assertEqual(sha(copy), hashlib.sha256(original).hexdigest())        # the stored clip is unchanged
        self.assertEqual(self.assets(rec), {"clips": [copy]})
        with open(copy, "r+b") as f:                                             # edit the stored copy in place
            f.seek(2000)
            f.write(b"\0" * 64)
        with self.assertRaises(cli.Stop) as e:
            self.assets(Record.load(self.root))
        self.assertIn("differs from the sha256 recorded", str(e.exception))
        self.assertIn("hosted", str(e.exception))

    def test_decision_row_states_facts_and_decide_py_knows_the_kind(self):
        """I3: no quote is written by code; the quote lives once, in the design note; decide.py lists kind hosted."""
        root = Path(hosted.__file__).resolve().parents[4]
        self.assertNotIn("Approve the hosted-clip", Path(hosted.__file__).read_text(encoding="utf-8"))
        note = (root / "docs/superpowers/specs/2026-12-07-eav-hosted-clip-route-design.md").read_text(encoding="utf-8")
        self.assertIn("Status: APPROVED 2026-12-07", note)
        self.assertEqual(note.count("Approve the hosted-clip design note and proceed."), 1)
        decide = (Path(hosted.__file__).resolve().parents[1] / "scripts" / "decide.py").read_text(encoding="utf-8")
        kinds = re.search(r"KIND: ([a-z_|\- ]+)\n", decide).group(1).split(" | ")
        self.assertIn(hosted.DECISION_KIND, kinds)
        self.assertEqual(hosted.DECISION_KIND, "hosted")

    def test_spec_file_must_be_a_relative_path_inside_the_specs_folder_and_not_a_symlink(self):
        (self.d / "sub").mkdir()
        os.symlink(self.clip, self.d / "sub" / "link.mp4")
        os.symlink(self.d / "clips", self.d / "linkdir")
        for bad in (str(self.clip), "../" + self.d.name + "/clips/s1.mp4", "clips/../../x.mp4", "sub/link.mp4",
                    "linkdir/s1.mp4"):
            self.write_spec(self.entry(file=bad))
            code, out = self.go()
            self.assertEqual(code, 2, (bad, out))
            self.assertIn("inside the spec's own folder", out)
        self.untouched()

    def test_gates_run_on_a_hash_verified_copy_not_the_source_path(self):
        from eav import facegate
        seen = []
        orig = facegate.gate

        def spy(path, out_dir=None, **kw):
            seen.append(Path(path).resolve())
            self.assertEqual(sha(path), sha(self.clip))
            return orig(path, out_dir, **kw)
        self.write_spec()
        with mock.patch.object(facegate, "gate", spy):
            self.assertEqual(self.go()[0], 0)
        self.assertEqual(len(seen), 1)
        self.assertNotEqual(seen[0], self.clip.resolve())
        self.assertFalse(list(self.root.glob(".hosted-stage-*")))                # the stage is cleaned up

    def test_malformed_or_unreadable_credit_ledger_refuses_never_reads_as_empty(self):
        self.write_spec()
        good = self.row(5, "job_x")
        for bad in ({**good, "credits": "5"}, {**good, "credits": -5}, {**good, "credits": True},
                    {**good, "month": "December"}, {**good, "job_id": 7}, "not a row"):
            self.credits.write_text(json.dumps({"schema": hosted.LEDGER_SCHEMA, "rows": [bad]}))
            code, out = self.go()
            self.assertEqual(code, 2, (bad, out))
            self.assertIn("hosted credit ledger", out)
        for text in ("{not json", "[]", json.dumps({"schema": "x", "rows": []})):
            self.credits.write_text(text)
            code, out = self.go()
            self.assertEqual(code, 2, (text, out))
            self.assertIn("hosted credit ledger", out)
        self.assertFalse([j for j in cli._jobs(Record.load(self.root)) if j["adopted"] and j["kind"] == "film_clips"])

    def test_a_crash_between_the_ledger_row_and_the_adoption_cannot_block_the_retry(self):
        self.write_spec()
        with mock.patch.object(cli, "_adopt_write", side_effect=OSError("disk gone")), \
                mock.patch.object(hosted.Credits, "remove", side_effect=OSError("also gone")):
            code, out = self.go()
        self.assertEqual(code, 2, out)
        self.assertIn("STOP: OSError: disk gone", out)                           # the original error is not masked
        self.assertIn("could not be taken back", out)                            # ... and the failed clean-up is said
        self.assertEqual(len(json.loads(self.credits.read_text())["rows"]), 1)   # the row was left behind
        code, out = self.go()                                                    # the retry is idempotent on the same sha
        self.assertEqual(code, 0, out)
        rows = json.loads(self.credits.read_text())["rows"]
        self.assertEqual([(r["job_id"], r["credits"]) for r in rows], [("job_test-0001", 20)])   # counted once
        self.assertIn(f"film 20/{hosted.FILM_CREDIT_CAP}", out)
        # the same vidIQ job with another file is still refused
        other = self.d / "clips" / "other.mp4"
        lavfi(other, seconds=8.5)
        self.write_spec(self.entry(file="clips/other.mp4", sha256=sha(other), key=f"{self.sid}-1y"))
        self.assertIn("already on the hosted credit ledger", self.go()[1])

    def test_terms_read_on_may_not_be_in_the_future(self):
        doc = json.loads(self.terms.read_text())
        doc["models"][MODEL]["read_on"] = "2999-01-01"
        fut = self.d / "future.json"
        fut.write_text(json.dumps(doc))
        why = hosted.terms_problems(MODEL, fut)
        self.assertTrue([w for w in why if "future" in w], why)
        self.write_spec()
        code, out = self.go(terms=fut)
        self.assertEqual(code, 2, out)
        self.assertIn("future", out)
        doc["models"][MODEL]["read_by"] = " \t "
        fut.write_text(json.dumps(doc))
        self.assertIn("read_by is not recorded", " ".join(hosted.terms_problems(MODEL, fut)))
        self.untouched()


class HostedUnits(unittest.TestCase):
    def test_geometry_is_a_pure_scale_then_only_the_overscan_crop(self):
        g = hosted.geometry(1280, 720)
        self.assertEqual((g["scale_factor"], g["scaled_size"], g["crop_px_each_side"]), (1.575, [2016, 1134], {"x": 48, "y": 27}))
        with self.assertRaises(hosted.Refused):                                  # too wide to cover the canvas's height
            hosted.geometry(2400, 1000)

    def test_allowed_models_and_caps_are_the_owners(self):
        self.assertEqual(sorted(hosted.MODELS), ["minimax-h3", "veo-3.1-fast", "veo-3.1-lite"])
        self.assertEqual((hosted.FILM_CREDIT_CAP, hosted.MONTH_CREDIT_CAP, hosted.TITLE_USD_CAP), (2640, 3600, 10.0))
        self.assertEqual({v[1] for v in hosted.MODELS.values()}, set(shotplan.HOSTED_RES))

    def test_the_shipped_policy_has_no_invented_rate(self):
        self.assertIsNone(hosted.usd_per_credit())


if __name__ == "__main__":
    unittest.main()
