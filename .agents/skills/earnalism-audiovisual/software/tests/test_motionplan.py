"""Hosted roles and the 1-in-10 cap (reference-v1, spec 3.6)."""
import json
import shutil
import unittest
from pathlib import Path
import tempfile

from eav import motionplan, orchestra


def routing():
    return orchestra.load_routing()


def shots(n, motion=()):
    out = [{"n": i} for i in range(1, n + 1)]
    for i, (tool, role) in motion:
        out[i - 1].update(motion_tool=tool, motion_role=role, start_still=f"s{i}.png")
    return out


def codes(rows):
    return sorted({c for c, _ in rows})


class MotionPlanTests(unittest.TestCase):
    def test_three_motion_shots_in_25_fails_two_passes(self):
        m = [(1, ("kling-4", "hands_prop")), (9, ("veo-3.1-lite", "acting_face")), (20, ("seedance-2.5", "environment_wide"))]
        self.assertEqual(codes(motionplan.check(shots(25, m), routing())), ["M1"])
        self.assertEqual(motionplan.check(shots(25, m[:2]), routing()), [])
        self.assertEqual(motionplan.check(shots(10, m[:1]), routing()), [])
        self.assertEqual(codes(motionplan.check(shots(9, m[:1]), routing())), ["M1"])

    def test_role_must_match_tool(self):
        bad = shots(20, [(1, ("kling-4", "acting_face"))])
        self.assertEqual(codes(motionplan.check(bad, routing())), ["M3"])
        wrong_tool = shots(20, [(1, ("runway-gen4.5", "hands_prop"))])
        self.assertEqual(codes(motionplan.check(wrong_tool, routing())), ["M2"])

    def test_minimax_h3_takes_object_and_wide_roles_only(self):
        ok = shots(20, [(1, ("minimax-h3", "insert_object")), (2, ("minimax-h3", "environment_wide"))])
        self.assertEqual(motionplan.check(ok, routing()), [])
        self.assertEqual(codes(motionplan.check(shots(20, [(1, ("minimax-h3", "acting_face"))]), routing())), ["M3"])

    def test_text_to_video_refused(self):
        s = shots(20, [(1, ("kling-4", "hands_prop"))])
        del s[0]["start_still"]
        self.assertEqual(codes(motionplan.check(s, routing())), ["M4"])

    def test_real_plan_shape_hosted_shots_count(self):
        plan = [{"n": i, "motion": "hosted" if i <= 5 else "wan", "hosted_res": "1280x720"} for i in range(1, 11)]
        self.assertIn("M1", codes(motionplan.check(plan, routing())))
        self.assertIn("M2", codes(motionplan.check(plan, routing())))   # a hosted shot names no tool

    def test_share_floors_and_zero_share_is_safe(self):
        r = dict(routing(), reference_v1={"max_motion_share": 0.3, "tools": ["kling-4"]})
        m = [(i, ("kling-4", "hands_prop")) for i in range(1, 5)]
        self.assertEqual(codes(motionplan.check(shots(13, m), r)), ["M1"])   # 4 of 13 is 30.8%: refused
        self.assertEqual(motionplan.check(shots(13, m[:3]), r), [])
        z = dict(routing(), reference_v1={"max_motion_share": 0, "tools": ["kling-4"]})
        self.assertEqual(codes(motionplan.check(shots(13, m[:1]), z)), ["M1"])

    def test_plain_shots_are_not_checked(self):
        self.assertEqual(motionplan.check(shots(5), routing()), [])


class CheckRequestTests(unittest.TestCase):
    def root(self, pipeline):
        d = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, d, True)
        rec = {"schema": "eav.record/1"}
        if pipeline:
            rec["pipeline"] = pipeline
        (d / "record.json").write_text(json.dumps(rec))
        return d

    def req(self, **kw):
        r = {"shot": 1, "model": "kling-4", "role": "hands_prop", "start_still": "s1.png", "shots": 20}
        r.update(kw)
        return r

    def test_legacy_title_request_unchanged(self):
        r = self.root(None)
        self.assertIsNone(motionplan.check_request(r, self.req(model="minimax-h3", role="x", start_still=None)))

    def test_reference_title_good_request_passes(self):
        self.assertIsNone(motionplan.check_request(self.root("reference-v1"), self.req()))

    def test_reference_title_refusals(self):
        r = self.root("reference-v1")
        for kw in ({"model": "minimax-h3"}, {"role": "acting_face"}, {"start_still": None}, {"shots": 9},
                   {"shots": None}):   # no plan and no count: the cap cannot be verified, so refuse
            with self.assertRaises(ValueError, msg=str(kw)) as cm:
                motionplan.check_request(r, self.req(**kw))
            self.assertIn("reference-v1", str(cm.exception))

    def test_plan_on_disk_counts_other_hosted_shots(self):
        r = self.root("reference-v1")
        d = r / "film" / "film-01" / "shots"
        d.mkdir(parents=True)
        plan = {"scene_id": "s1", "shots": [{"n": i, "motion": "hosted" if i in (2, 3) else "wan"} for i in range(1, 11)]}
        (d / "s1.json").write_text(json.dumps(plan))
        (d / "s1.input.json").write_text("{}")
        with self.assertRaises(ValueError):
            motionplan.check_request(r, self.req(scene="s1", shots=None))
        with self.assertRaises(ValueError):   # the plan on disk wins over a large count from the caller
            motionplan.check_request(r, self.req(scene="s1", shots=1000))



class HostedCapThroughVetEntry(unittest.TestCase):
    def test_five_hosted_in_ten_refused_with_the_scene_from_the_spec_file(self):
        from eav import hosted
        from eav.adopt import Refused
        d = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, d, True)
        (d / "record.json").write_text(json.dumps({"pipeline": "reference-v1"}))
        sh = d / "film" / "film-01" / "shots"
        sh.mkdir(parents=True)
        plan = {"scene_id": "f01s001", "shots": [{"n": i, "motion": "hosted" if i <= 5 else "wan"} for i in range(1, 11)]}
        (sh / "f01s001.json").write_text(json.dumps(plan))
        entry = {"shot": 1, "model": "kling-4", "role": "hands_prop", "start_still_sha256": "a" * 64}   # no "scene"
        with self.assertRaises(Refused) as cm:
            hosted.vet_entry(entry, d, 1, {}, 10, root=d, scene="f01s001")
        self.assertIn("5 hosted motion shots in 10", str(cm.exception))
        with self.assertRaises(Refused) as cm:   # a caller that forgets the scene is refused, not waved through
            hosted.vet_entry(entry, d, 1, {}, 10, root=d)
        self.assertIn("cannot verify", str(cm.exception))


class HostedGuardTests(unittest.TestCase):
    def test_vet_entry_guard_only_for_reference_v1(self):
        from eav import hosted
        from eav.adopt import Refused
        d = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, d, True)
        (d / "record.json").write_text(json.dumps({"pipeline": "reference-v1"}))
        entry = {"model": "minimax-h3", "role": "hands_prop", "start_still_sha256": "a" * 64}
        with self.assertRaises(Refused) as cm:
            hosted.vet_entry(entry, d, 1, {}, 10, root=d)
        self.assertIn("reference-v1", str(cm.exception))
        (d / "record.json").write_text(json.dumps({}))
        with self.assertRaises(Refused) as cm:   # legacy: passes the guard, then fails on its own missing fields
            hosted.vet_entry(entry, d, 1, {}, 10, root=d)
        self.assertNotIn("reference-v1", str(cm.exception))


if __name__ == "__main__":
    unittest.main()
