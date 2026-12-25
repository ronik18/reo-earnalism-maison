"""Offline check of the footage rule's exit code (no media needed)."""
import math

from measure_rd4 import code_disc, exit_code, no_verdict


def res(by_frame, whole, needed=4664):
    return {"pass_by_frame": by_frame >= needed, "pass_whole_shots": whole >= needed}


assert exit_code(res(4807, 4722), partial=False) == 0
assert exit_code(res(4725, 4640), partial=False) == 1  # by frame passes, whole shots fail
assert exit_code(res(4616, 4531), partial=False) == 1
assert exit_code(res(4807, 4722), partial=True) == 2  # part of the film, or clips substituted: no verdict
assert exit_code(res(4725, 4640), partial=True) == 2
assert not no_verdict(None, {}, "master.mp4", 1)
assert no_verdict(None, {}, "master.mp4", 3)  # a sampled run never passes: a skipped frame may fail
assert no_verdict([7], {}, "master.mp4", 1)
assert no_verdict(None, {"07": "clip"}, "master.mp4", 1)
assert no_verdict(None, {}, None, 1)


def third(d):
    return math.pi * d[2] ** 2 / (1920 * 1080) >= 1 / 3          # all these discs lie inside the frame


for shot in (36, 42, 43, 57):
    assert third(code_disc(shot, 0, 100))
assert not third(code_disc(45, 100, 267))                        # the Moon's-ring framing stays uncounted
assert not third(code_disc(46, 0, 115)) and third(code_disc(46, 40, 115))
assert code_disc(1, 0, 100) is None                              # every other shot is read from its pixels
print("ok")
