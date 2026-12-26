#!/usr/bin/env python3
"""R-D4 for version 9: master-v23/measure_rd4.py with the coded discs of shots 42 and 43 where version 9 draws them
(master-v24c/measure_rd4_v24c.py, accepted by the lane C clip review).  Same arguments.  Run -B."""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "master-v24c"))
import measure_rd4_v24c as C          # noqa: E402

if __name__ == "__main__":
    sys.exit(C.M.main())
