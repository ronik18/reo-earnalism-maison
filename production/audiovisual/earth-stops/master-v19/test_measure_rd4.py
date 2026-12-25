"""Offline check of the footage rule's exit code (no media needed)."""
from measure_rd4 import exit_code, no_verdict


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
print("ok")
