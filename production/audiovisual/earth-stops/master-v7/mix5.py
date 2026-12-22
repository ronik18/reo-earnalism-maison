#!/usr/bin/env python3
"""Run a sound tool with cue list records/timing-overrides-v7-2.json (shot 60 tick on the figure).  python3 -B mix5.py arrange_mix|arrange_mix3|measure_mix ARGS"""
import json, runpy, sys
from pathlib import Path
M = Path(__file__).resolve().parent
SOUND = M.parent / "sound"
sys.dont_write_bytecode = True
sys.path.insert(0, str(SOUND))
import arrange_mix as am  # noqa: E402
_orig = am.retime_rows


def retime_rows(timing):
    import importlib.util
    spec = importlib.util.spec_from_file_location("retime_cues", SOUND / "retime_cues.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    T = m.Timing(timing, M / "records/timing-overrides-v7-2.json")
    R = m.compute(T)
    heard = json.loads((M / "records/timing-overrides-v7-2.json").read_text())["sound_cue_times"]["shot60_tick_s"]
    ticks = [t for t in R["ticks"] if t["shot"] == 60 and t["label"] == "about 1.3 ms"]
    if len(ticks) != 1:
        raise SystemExit(f"mix5: expected one shot 60 tick, found {len(ticks)}")
    ticks[0]["time"], ticks[0]["members"] = heard, [heard]
    return R, T


am.retime_rows = retime_rows
tool, args = sys.argv[1], sys.argv[2:]
if tool == "arrange_mix":
    sys.exit(am.main(args))
sys.argv = [str(SOUND / f"{tool}.py")] + args
runpy.run_path(str(SOUND / f"{tool}.py"), run_name="__main__")
