"""Helper for test_layers.py, run by the RENDER venv's python (it needs bpy): renders each case of a JSON file {name: spec} at its
own tiny size with earth_scene.build_and_render and records scene state. Not a test. Usage:
  python _switch_probe.py CASES.json DATA_DIR OUT_DIR
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import earth_scene as SC  # noqa: E402
import earth_spec as ES  # noqa: E402


def main():
    cases = json.load(open(sys.argv[1]))
    data, out = sys.argv[2], sys.argv[3]
    state = {}
    import bpy
    for name, spec in cases.items():
        spec = {**spec, "name": name}
        v = ES.validate(spec, data_dir=data)
        SC.build_and_render(v, data, out, [1])
        objs = bpy.data.objects
        state[name] = {"objects": sorted(o.name for o in objs),
                       "cloud_visible_shadow": objs["Clouds"].visible_shadow if "Clouds" in objs else None,
                       "sun_energy": objs["Sun"].data.energy}
    json.dump(state, open(os.path.join(out, "state.json"), "w"))
    print("PROBE DONE")


if __name__ == "__main__":
    main()
