import json
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from eav import schedule


def st(**kw):
    s = {"owner_sitting_done": True, "narration": "todo", "sheets": "todo", "music": "todo", "scenes": {}, "running": 0}
    s.update(kw)
    return s


def acts(rows):
    return [(r["action"], r["scene"]) for r in rows]


class ScheduleTests(unittest.TestCase):
    def test_nothing_before_owner_sitting(self):
        self.assertEqual(schedule.ready(st(owner_sitting_done=False)), [])

    def test_three_jobs_start_together(self):
        self.assertEqual(acts(schedule.ready(st())), [("narration", None), ("sheets", None), ("music", None)])

    def test_scene_batch_waits_for_sheets_and_plan(self):
        sc = {"s1": {"plan_approved": True, "stills": "todo", "render": "todo"},
              "s2": {"plan_approved": False, "stills": "todo", "render": "todo"}}
        self.assertNotIn(("stills", "s1"), acts(schedule.ready(st(scenes=sc))))
        r = acts(schedule.ready(st(scenes=sc, sheets="done", narration="done", music="done")))
        self.assertEqual(r, [("stills", "s1")])

    def test_render_after_stills(self):
        sc = {"s1": {"plan_approved": True, "stills": "done", "render": "todo"},
              "s2": {"plan_approved": True, "stills": "running", "render": "todo"},
              "s3": {"plan_approved": True, "stills": "done", "render": "done"}}
        r = acts(schedule.ready(st(scenes=sc, sheets="done", narration="done", music="done")))
        self.assertEqual(r, [("render", "s1")])

    def test_respects_max_parallel(self):
        self.assertEqual(len(schedule.ready(st(), max_parallel=2)), 2)
        self.assertEqual(len(schedule.ready(st(running=1), max_parallel=2)), 1)
        self.assertEqual(schedule.ready(st(running=8)), [])

    def root(self):
        d = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, d, True)
        return d

    def test_state_of_missing_files_is_todo(self):
        s = schedule.state_of(self.root())
        self.assertEqual((s["owner_sitting_done"], s["narration"], s["sheets"], s["music"], s["scenes"]),
                         (False, "todo", "todo", "todo", {}))

    def test_owner_sitting_needs_content(self):
        d = self.root()
        f = d / "owner-sitting.json"
        for bad in ("", "{}", "not json", json.dumps({"schema": schedule.SITTING_SCHEMA}),
                    json.dumps({"schema": schedule.SITTING_SCHEMA, "quote": " ", "at": "2026-12-14"}),
                    json.dumps({"schema": schedule.SITTING_SCHEMA, "quote": "go", "at": "yesterday"}),
                    json.dumps({"schema": "x/1", "quote": "go", "at": "2026-12-14"})):
            f.write_text(bad)
            self.assertFalse(schedule.state_of(d)["owner_sitting_done"], bad)
        f.write_text(json.dumps({"schema": schedule.SITTING_SCHEMA, "quote": "go ahead", "at": "2026-12-14"}))
        self.assertTrue(schedule.state_of(d)["owner_sitting_done"])

    def record(self, d, jobs, imported=(), ended=(), picks=None, scoped=None):
        arts = [{"kind": "colab_job", "meta": {"job_id": j, "job_kind": k}} for j, k in jobs]
        ev = [{"stage": "import", "result": "accepted", "detail": {"job_id": j}} for j in imported]
        ev += [{"stage": "job", "result": "closed", "detail": {"job_id": j}} for j in ended]
        ev += [{"stage": "cli", "result": "job_target", "detail": {"job_id": j, **v}} for j, v in (scoped or {}).items()]
        if picks:
            arts.append({"kind": "stills_pick", "meta": {"job_id": "x", "choices": {k: 1 for k in picks}}})
        (d / "record.json").write_text(json.dumps({"events": ev, "artifacts": arts}))

    def test_narration_and_music_from_the_jobs_ledger(self):
        d = self.root()
        self.record(d, [("n1", "narration"), ("n2", "narration"), ("m1", "music")], imported=["n1", "m1"])
        s = schedule.state_of(d)
        self.assertEqual((s["narration"], s["music"], s["running"]), ("running", "done", 1))   # n2 not imported
        self.record(d, [("n1", "narration"), ("n2", "narration")], imported=["n1"], ended=["n2"])
        self.assertEqual(schedule.state_of(d)["narration"], "done")   # a closed chunk is not live

    def test_a_running_sheets_job_reads_running_not_todo(self):
        d = self.root()
        self.record(d, [("sh1", "sheets")])
        s = schedule.state_of(d)
        self.assertEqual((s["sheets"], s["running"]), ("running", 1))
        self.record(d, [("sh1", "sheets")], imported=["sh1"])
        st_ = schedule.state_of(d)   # imported, owner's picks not frozen yet
        self.assertEqual((st_["sheets"], st_["running"]), ("awaiting_pick", 0))
        (d / "owner-sitting.json").write_text(json.dumps({"schema": schedule.SITTING_SCHEMA, "quote": "go",
                                                          "at": "2026-12-14"}))
        self.assertNotIn("sheets", [a["action"] for a in schedule.ready(schedule.state_of(d))])

    def test_a_job_being_superseded_or_closed_is_not_running(self):
        d = self.root()
        self.record(d, [("n1", "narration")])
        d2 = json.loads((d / "record.json").read_text())
        d2["events"].append({"stage": "job", "result": "superseding", "detail": {"job_id": "n1"}})
        (d / "record.json").write_text(json.dumps(d2))
        s = schedule.state_of(d)
        self.assertEqual((s["narration"], s["running"]), ("todo", 0))

    def test_a_partial_freeze_is_not_done(self):
        d = self.root()
        (d / "refs").mkdir()
        refs = {"schema": "eav.refs/1", "anchors": {"anchor-a-b": {"sha256": "a" * 64}, "anchor-c-d": {}},
                "plates": {"plate-x-day": {"sha256": "b" * 64}}}
        (d / "refs" / "refs.json").write_text(json.dumps(refs))
        self.assertEqual(schedule.state_of(d)["sheets"], "todo")
        refs["anchors"]["anchor-c-d"] = {"sha256": "c" * 64}
        (d / "refs" / "refs.json").write_text(json.dumps(refs))
        self.assertEqual(schedule.state_of(d)["sheets"], "done")
        self.record(d, [("sh2", "sheets")])   # a further sheets job still to import: running again
        self.assertEqual(schedule.state_of(d)["sheets"], "running")

    def test_sheets_from_refs_json(self):
        d = self.root()
        (d / "sheets").mkdir()
        (d / "sheets" / "cand.png").write_bytes(b"x")
        self.assertEqual(schedule.state_of(d)["sheets"], "todo")   # a candidate is not a frozen pick
        (d / "refs").mkdir()
        (d / "refs" / "refs.json").write_text(json.dumps({"schema": "eav.refs/1", "anchors": {"anchor-a-b": {"sha256": "a" * 64}},
                                                           "plates": {"plate-x-day": {"sha256": "b" * 64}}}))
        self.assertEqual(schedule.state_of(d)["sheets"], "done")

    def scene(self, d, shots, approved=True):
        f = d / "film" / "film-01"
        (f / "shots").mkdir(parents=True)
        (f / "shots" / "f01s001.json").write_text(json.dumps({"scene_id": "f01s001", "shots": shots}))
        return f

    def test_scene_state_uses_real_paths_picks_and_sketch(self):
        d = self.root()
        f = self.scene(d, [{"n": 1, "motion": "wan"}, {"n": 2, "motion": "sketch"}])
        with mock.patch.object(schedule.shotplan, "require_approved", return_value={}):
            self.record(d, [])
            sc = schedule.state_of(d)["scenes"]["f01s001"]
            self.assertEqual((sc["plan_approved"], sc["stills"], sc["render"]), (True, "todo", "todo"))
            self.record(d, [], picks=["f01s001-1"])   # the sketch shot has no still and needs none
            self.assertEqual(schedule.state_of(d)["scenes"]["f01s001"]["stills"], "done")
            (f / "film-01-f01s001.mp4").write_bytes(b"x")
            self.assertEqual(schedule.state_of(d)["scenes"]["f01s001"]["render"], "done")
        sc = schedule.state_of(d)["scenes"]["f01s001"]   # require_approved refuses the unapproved plan
        self.assertFalse(sc["plan_approved"])

    def test_scene_stills_running_for_a_built_scene_job(self):
        d = self.root()
        self.scene(d, [{"n": 1, "motion": "wan"}])
        self.record(d, [("j1", "stills")], scoped={"j1": {"scene": "f01s001"}})
        self.assertEqual(schedule.state_of(d)["scenes"]["f01s001"]["stills"], "running")
        self.assertEqual(schedule.state_of(d)["running"], 1)


class CliTests(unittest.TestCase):
    def test_commands_register_and_refuse_duplicates(self):
        import argparse
        from eav import cli_motion
        def fresh():
            sub = argparse.ArgumentParser().add_subparsers()
            return lambda name, **kw: sub.add_parser(name, **kw)
        cmds = {}
        cli_motion.register(fresh(), cmds)
        add = fresh()
        self.assertEqual(sorted(cmds), ["motion-samples", "schedule"])
        cli_motion.register(add, cmds)   # a second _parser() call re-registers our own functions
        with self.assertRaises(ValueError):
            cli_motion.register(add, {"schedule": print})

    def test_schedule_command_prints_json(self):
        import contextlib
        import io
        from eav import cli
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d, True)
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = cli.main(["schedule", "--root", d])
        self.assertEqual(rc or 0, 0)
        # main() adds a Next: line after the JSON
        self.assertEqual(json.JSONDecoder().raw_decode(buf.getvalue())[0]["ready"], [])


if __name__ == "__main__":
    unittest.main()
