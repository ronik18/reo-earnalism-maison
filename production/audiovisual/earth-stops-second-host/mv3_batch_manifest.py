"""Offline MV-3 byte/provenance manifest. Never render, upload or grant admission.

Receipt frame ownership is restricted to each process's frames_requested. Preserved
frames copied into a restart receipt do not acquire that restart's clock. PNG mtimes
recover filesystem completion intervals only; they are not monotonic render timers.
"""
from __future__ import annotations

import argparse
import ast
from datetime import datetime, timezone
from email.parser import BytesParser
import hashlib
import json
import math
from pathlib import Path
import re
import sys

from PIL import Image

SHA = re.compile(r"[0-9a-f]{64}\Z")
MAPS = {"day_8192.png", "water_mask.png", "night_soft.png", "cloud_combined_2048.tif"}


class Refused(ValueError):
    pass


def _read(path):
    path = Path(path)
    before = path.stat()
    raw = path.read_bytes()
    after = path.stat()
    if (before.st_ino, before.st_size, before.st_mtime_ns, before.st_ctime_ns) != (
            after.st_ino, after.st_size, after.st_mtime_ns, after.st_ctime_ns):
        raise Refused("input changed while being read: " + path.name)
    return raw, hashlib.sha256(raw).hexdigest()


def _json(path):
    raw, digest = _read(path)
    value = json.loads(raw)
    if not isinstance(value, dict):
        raise Refused("receipt/spec is not a JSON object")
    return value, digest


def _named(directory, name):
    if not isinstance(name, str) or Path(name).name != name or name in ("", ".", ".."):
        raise Refused("pin names must be simple file names")
    path = Path(directory) / name
    if path.is_symlink() or not path.is_file():
        raise Refused("missing/nonregular pinned file: " + name)
    return path


def _image(path):
    raw, digest = _read(path)
    # Decode the same bytes just hashed, not a second potentially changed path.
    import io
    with Image.open(io.BytesIO(raw)) as image:
        image.load()
        return {"sha256": digest, "decoded_sha256": hashlib.sha256(image.tobytes()).hexdigest(),
                "mode": image.mode, "size": list(image.size), "bytes": len(raw), "format": image.format}


def _timestamp(value):
    try:
        when = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if when.tzinfo is None:
            raise ValueError
        return when.timestamp()
    except (AttributeError, TypeError, ValueError):
        raise Refused("receipt process start/finish requires an aware timestamp") from None


def _seconds(value):
    return type(value) in (float, int) and math.isfinite(value) and value >= 0


def build_manifest(receipts, spec, code_dir, data_dir, frames_dir, first, last, blender_metadata):
    """Validate complete requested range; raise on missing/tampered evidence, never wait.

    Historical mtimes must be collected at the producer before copying PNGs. An
    archive extraction's timestamps cannot prove original process timings.
    """
    if type(first) is not int or type(last) is not int or not 1 <= first <= last <= 430:
        raise Refused("frame range must be within 1..430")
    shot, shot_sha = _json(spec)
    render = shot.get("render")
    if shot.get("name") != "mv-3" or shot.get("seed") != 414 or not isinstance(render,dict) or any(
            render.get(k) != v for k,v in {"width":2560,"height":1440,"samples":48}.items()):
        raise Refused("spec must be MV-3, seed414, native2560x1440, samples48")
    runs = []
    for receipt in receipts:
        doc, digest = _json(receipt)
        bounds = doc.get("frames_requested")
        if not isinstance(bounds, list) or len(bounds) != 2 or any(type(n) is not int for n in bounds) or not 1 <= bounds[0] <= bounds[1] <= 430:
            raise Refused("receipt requested range is missing/invalid")
        if doc.get("shot_sha256") != shot_sha or not isinstance(doc.get("frames"), dict):
            raise Refused("receipt spec binding/frames differ")
        runs.append((doc, digest))
    if not runs:
        raise Refused("at least one producer receipt is required")
    code_pins, input_pins = runs[0][0].get("code_pins"), runs[0][0].get("input_pins")
    if not isinstance(code_pins, dict) or not {"earth_scene.py","earth_spec.py","atmosphere_pass.py"} <= set(code_pins):
        raise Refused("complete renderer code pins are required")
    if not isinstance(input_pins, dict) or set(input_pins) != MAPS:
        raise Refused("all four production map pins are required")
    for doc, _ in runs:
        if doc.get("code_pins") != code_pins or doc.get("input_pins") != input_pins:
            raise Refused("producer receipts have different code/input pins")
    if {p.name for p in Path(code_dir).glob("*.py")} != set(code_pins):
        raise Refused("renderer code closure includes unpinned or missing Python files")
    for name, digest in code_pins.items():
        if not isinstance(digest, str) or not SHA.fullmatch(digest) or _read(_named(code_dir, name))[1] != digest:
            raise Refused("renderer code pin mismatch: " + name)
    entry = _read(_named(code_dir, "earth_scene.py"))[0].decode("utf-8")
    assignments = {}
    for node in ast.walk(ast.parse(entry)):
        if isinstance(node,ast.Assign):
            for target in node.targets:
                assignments.setdefault(ast.unparse(target),[]).append(ast.dump(node.value))
    if assignments.get("sc.cycles.seed") != [ast.dump(ast.parse("v['seed']",mode="eval").body)] or assignments.get(
            "sc.cycles.use_animated_seed") != [ast.dump(ast.Constant(value=False))]:
        raise Refused("pinned renderer does not establish spec seed and disabled animated seed without overrides")
    for name, expected in input_pins.items():
        actual = _image(_named(data_dir, name))
        if not isinstance(expected, dict) or any(actual.get(k) != expected.get(k) for k in ("sha256","decoded_sha256","mode","size")):
            raise Refused("map file/decode pin mismatch: " + name)
    raw_metadata, metadata_sha = _read(blender_metadata)
    metadata = BytesParser().parsebytes(raw_metadata)
    if metadata.get("Name", "").casefold() != "bpy" or metadata.get("Version") != "5.3.1":
        raise Refused("actual supplied runtime distribution must be bpy5.3.1")
    environment = {"blender_version":"5.3.1", "metadata_sha256":metadata_sha,
                   "basis":"supplied runtime bpy distribution METADATA; not independent historical process attestation"}
    cache = {}
    def frame(number, doc):
        key = str(number)
        claimed = doc["frames"].get(key)
        if not isinstance(claimed, dict):
            raise Refused(f"missing producer frame receipt: {number}")
        path = _named(frames_dir, f"mv-3_{number:04d}.png")
        if number not in cache:
            before = path.stat()
            actual = _image(path)
            after = path.stat()
            if (before.st_ino,before.st_mtime_ns,before.st_ctime_ns,before.st_size) != (
                    after.st_ino,after.st_mtime_ns,after.st_ctime_ns,after.st_size):
                raise Refused(f"frame changed during inspection: {number}")
            if actual["mode"] != "RGB" or actual["size"] != [2560,1440] or actual["format"] != "PNG":
                raise Refused(f"frame not complete native RGB PNG: {number}")
            cache[number] = (actual, after.st_mtime_ns)
        actual, mtime_ns = cache[number]
        if any(actual[k] != claimed.get(v) for k,v in (("sha256","PNG_sha256"),("decoded_sha256","RGB_sha256"),("bytes","bytes"))):
            raise Refused(f"frame file/decode pin mismatch: {number}")
        started = _timestamp(doc.get("started_at"))
        if mtime_ns/1e9 <= started or (doc.get("finished_at") and mtime_ns/1e9 > _timestamp(doc["finished_at"])):
            raise Refused(f"stale/out-of-process PNG timestamp: {number}")
        return actual, mtime_ns
    rows, holds = [], []
    for number in range(first, last+1):
        producers = [(doc,digest) for doc,digest in runs if doc["frames_requested"][0] <= number <= doc["frames_requested"][1] and str(number) in doc["frames"]]
        if len(producers) != 1:
            raise Refused(f"frame {number} needs exactly one producing receipt (not preserved rows)")
        doc, producer_sha = producers[0]
        actual, mtime_ns = frame(number, doc)
        measured = doc["frames"][str(number)].get("timing")
        if not isinstance(measured,dict) or any(measured.get(k) != v for k,v in {
                "frame":number,"w":2560,"h":1440,"samples":48,"engine":"CYCLES-CPU"}.items()):
            raise Refused(f"frame render settings/timing binding missing: {number}")
        stages = {k:measured.get(k) for k in ("surface_seconds","atmosphere_seconds")}
        if not all(_seconds(v) for v in stages.values()):
            raise Refused(f"missing measured stage seconds: {number}")
        start = _timestamp(doc["started_at"])
        first_of_run = number == doc["frames_requested"][0]
        if first_of_run:
            interval = mtime_ns/1e9-start
            basis = "producer started_at to first PNG mtime; includes startup and unattributed overhead"
        else:
            try:
                _, prior_ns = frame(number-1, doc)
                interval = (mtime_ns-prior_ns)/1e9
                basis = "consecutive PNG mtime difference in the SAME producer receipt/process"
            except (Refused, OSError):
                interval, basis = None, "prior consecutive same-process completion unavailable"
        total = sum(stages.values())
        if interval is not None and (interval <= 0 or interval + .05 < total):
            raise Refused(f"nonpositive or stage-inconsistent PNG completion interval: {number}")
        holds.append(f"frame {number}: full monotonic frame wall/startup split unavailable; filesystem interval only")
        rows.append({"frame":number,"path":f"mv-3_{number:04d}.png","PNG_sha256":actual["sha256"],
            "RGB_sha256":actual["decoded_sha256"],"bytes":actual["bytes"],"mode":"RGB","size":[2560,1440],
            "producer_receipt_sha256":producer_sha,"producer_pid":doc.get("pid"),"producer_started_at":doc["started_at"],
            "blender":environment,"entry_script_sha256":code_pins["earth_scene.py"],"all_map_sha256":{n:v["sha256"] for n,v in input_pins.items()},
            "spec_sha256":shot_sha,"code_pins":code_pins,"samples":48,"seed":414,"use_animated_seed":False,
            "PNG_mtime_ns":mtime_ns,"timing":{"status":"HOLD_FULL_WALL_UNRECORDED",
                "measured_stages_seconds":stages,"stage_total_seconds":round(total,6),
                "filesystem_completion_interval_seconds":round(interval,6) if interval is not None else None,
                "interval_basis":basis,"first_frame_of_process":first_of_run,"full_frame_monotonic_wall_seconds":None,
                "startup_seconds":None,"startup_and_other_unattributed_seconds":round(interval-total,6) if first_of_run and interval is not None else None,
                "limitations":"PNG mtimes omit later cleanup/receipt work; filesystem clock and original producer timestamps are assumed, not monotonic proof"}})
    return {"schema":"eav.mv3-batch-manifest/1","status":"HOLD_TIMING_AND_INDEPENDENT_ADMISSION",
        "range":[first,last],"completed_count":len(rows),"byte_and_pin_validation":"COMPLETE",
        "accepted":False,"admission":"conditional production admission only; frames30/150 and temporal24 review remain pending",
        "source_receipt_sha256":[digest for _,digest in runs],"spec_sha256":shot_sha,
        "code_pins":code_pins,"input_pins":input_pins,"runtime_environment":environment,"frames":rows,
        "open":["independent frame30 and150 review", "independent temporal24 review", *holds]}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--receipt",action="append",required=True)
    for name in ("spec","code-dir","data-dir","frames-dir","blender-metadata","output"):
        parser.add_argument("--"+name,required=True)
    parser.add_argument("--first",type=int,required=True);parser.add_argument("--last",type=int,required=True)
    args = vars(parser.parse_args(argv));output = Path(args.pop("output"));args["receipts"] = args.pop("receipt")
    try:
        manifest = build_manifest(**args)
        encoded = json.dumps(manifest,indent=2,sort_keys=True,allow_nan=False)+"\n"
        # Never overwrite a rendered frame, checkpoint, prior manifest or symlink.
        with output.open("x", encoding="utf-8") as handle:
            handle.write(encoded)
    except (Refused,OSError,ValueError,TypeError) as exc:
        # Exception messages contain only basename/frame identifiers, never input JSON or URL values.
        print("HOLD: "+str(exc) if isinstance(exc,Refused) else "HOLD: unreadable or malformed local evidence",file=sys.stderr)
        return 1
    print(f"COMPLETE {manifest['completed_count']} native frames; HOLD timing/independent admission")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
