#!/usr/bin/env python3
"""Version 9, lane A (master folder v24): shot 12 after the lane review (v9a-clips-review-20261226.md).  diag.py runs
unchanged; one more step: the label `ground held still` fades with its leader (frames 138 to 148) and no longer stays
bright after it has gone.  Nothing else changes.  Maker's code.

    shot12_v24.py --stills DIR F ...      (python -B, EAV_SCRATCH set)
    shot12_v24.py --out                   the clip, into media/diagram-master-v24a/
"""
import contextlib
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import diag                        # noqa: E402


def main(argv):
    build = diag.build

    def with_label(n):
        V, P = build(n)
        import rollout as RO
        under = V.recipe

        @contextlib.contextmanager
        def recipe(m):
            with under(m) as spec:
                base = RO.SCENES[m]

                def scene(s, t):
                    pr, st = base(s, t)
                    gone = 1.0 - diag.ease((t * 24.0 - diag.GROW0) / 10.0)        # as the dot and the leader in diag.py
                    return [dict(p, alpha=p["alpha"] * gone) if p.get("key") == "ground" else p for p in pr], st
                RO.SCENES[m] = scene
                try:
                    yield spec
                finally:
                    RO.SCENES[m] = base
        V.recipe = recipe
        return V, P

    diag.build = with_label
    diag.main(["12"] + argv)


if __name__ == "__main__":
    main(sys.argv[1:])
