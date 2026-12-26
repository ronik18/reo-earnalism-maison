#!/usr/bin/env python3
"""Offline checks of the two gates Codex asked for on 25 December 2026. Run with python -B."""
import json
from pathlib import Path

import apply_verdicts as A
import take_rows as T

H, K = "a" * 64, "b" * 64
ACCEPT = f"Reviewer: one\n| 7 | {H} | ACCEPT AS CLIP | fine |\n"
BACK = f"Reviewer: two\n| 7 | {H} | SEND BACK | edge |\n"


def test_send_back_wins_in_either_order():
    for texts in ([ACCEPT, BACK], [BACK, ACCEPT]):
        ok, sent = A.decide(texts)
        assert not any(ok) and (7, H) in sent
    assert A.decide([ACCEPT])[0] == [{(7, H)}]
    bare = "Reviewer: three\n| 7 | no hash given | SEND BACK | edge |\n"
    assert not any(A.decide([ACCEPT, bare])[0])


def test_an_accepted_row_is_held_by_a_hashless_send_back():
    bare = "Reviewer: three\n| 7 | no hash given | SEND BACK | edge |\n"
    rows = {7: {"shot": 7, "sha256": H}}
    for texts in ([ACCEPT, bare], [bare, ACCEPT], [bare]):
        assert A.held(rows, A.decide(texts)[1]) == [7]
    assert A.held(rows, A.decide([ACCEPT, BACK])[1]) == [7]
    assert A.held({7: {"shot": 7, "sha256": K}}, A.decide([BACK])[1]) == []
    assert A.held(rows, A.decide([ACCEPT])[1]) == []


def test_untouched_staging_copy_is_refused():
    staging = {"rows": [{"shot": 7, "sha256": K}], "pending": []}
    lanes = {"a": {"pending": [{"shot": 7, "sha256": H}]}}
    assert T.required(staging, lanes, [])
    taken = {"rows": [{"shot": 7, "sha256": H}], "pending": []}
    assert not T.required(taken, lanes, [])
    assert T.required({"rows": [], "pending": [{"shot": 7, "sha256": H}]}, lanes, [])
    keep = [{"shot": 7, "lane_sha256": H, "keep_sha256": K, "reason": "sent back", "by": "root"}]
    assert not T.required(staging, lanes, keep)
    assert T.required(staging, lanes, [dict(keep[0], reason="")])
    edl = {"shots": [{"shot": 7, "source": {"sha256": K}}]}
    assert T.required(taken, lanes, [], edl) and not T.required(staging, lanes, keep, edl)


def test_the_real_staging_copy_before_import_is_refused():
    v = Path(__file__).resolve().parent
    lanes = {k: json.loads((v.parent / f"master-v22{k}/inputs/picture-fixes.json").read_text()) for k in "abc"}
    now = json.loads((v / "inputs/picture-fixes.json").read_text())
    assert T.required(dict(now, pending=[]), lanes, [])


if __name__ == "__main__":
    for name, fn in sorted(globals().items()):
        if name.startswith("test_"):
            fn()
    print("ok")
